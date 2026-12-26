import sys

import pygame

from digit_examples import (
    CANVAS_SIZE,
    alignment_offset,
    exact_pixel_similarity,
    filled_pixels,
    load_example_matrix,
    load_references,
    measure_canvas,
    pixel_neighborhood,
    rank_references,
    save_example,
    tolerant_pixel_similarity,
)


PIXEL_SCALE = 25
SCREEN_WIDTH = SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE
SCREEN_SIZE = CANVAS_SIZE * PIXEL_SCALE
BLACK_RGB = (0, 0, 0)
WHITE_RGB = (255, 255, 255)
GREY_RGB = (72, 72, 72)
BLUE_RGB = (112, 164, 243)
DARK_BLUE_RGB = (33, 44, 68)
EXAMPLE_RGB = (249, 184, 99)
OVERLAP_RGB = (100, 220, 150)
TOLERANCE_RGBA = (225, 225, 225, 85)
NEAR_MATCH_RGB = (174, 218, 188)
STATUS_HEIGHT = 52
COMPARISON_WIDTH = 304
MATCH_ROW_HEIGHT = 62
MATCH_LIST_TOP = 77
COMPARISON_HEIGHT = MATCH_LIST_TOP + 10 * MATCH_ROW_HEIGHT + 35
KEYPAD_DIGITS = (
    pygame.K_KP0, pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4,
    pygame.K_KP5, pygame.K_KP6, pygame.K_KP7, pygame.K_KP8, pygame.K_KP9,
)


class DrawDigit:
    def __init__(self, canvasSize=CANVAS_SIZE, screenSize=SCREEN_SIZE):
        self.canvas_size = canvasSize
        self.screen_size = screenSize
        self.pixel_scale = self.screen_size // self.canvas_size
        grid_size = self.canvas_size * self.pixel_scale
        self.grid_rect = pygame.Rect(self.pixel_scale, self.pixel_scale, grid_size, grid_size)
        self.comparison_button = pygame.Rect(8, self.grid_rect.bottom + STATUS_HEIGHT, 145, 30)
        self.comparison_panel = None
        self.comparison_dirty = False
        self.with_tolerance = False
        self.best_reference = None
        self.references = []
        self.skipped_references = 0
        self.grid_surface = None
        self.canvas_matrix = None
        self.example_matrix = None
        self.example_offset = (0, 0)
        self.example_path_input = None
        self.example_error = None
        self.center_range = range(0)
        self.last_pos = None
        self.screen = None
        self.font = None
        self.status_font = None
        self.ink = None
        self.clock = None
    
    def init(self):
        self.setScreen()
        self.setCanvasMatrix()
        self.setInk()
        self.setFont()
        self.setClock()

    def setCanvasMatrix(self):
        self.canvas_matrix = [
            [0 for _ in range(self.canvas_size)] for _ in range(self.canvas_size)
        ]

    def clearCanvas(self):
        self.ink.fill(BLACK_RGB)
        self.setCanvasMatrix()
        self.center_range = range(0)
        self.last_pos = None
        self.comparison_dirty = True

    def setScreen(self, caption="Рисование в Pygame"):
        pygame.init()
        self.resizeScreen()
        pygame.display.set_caption(caption)
        pygame.key.stop_text_input()

    def resizeScreen(self):
        width = max(self.grid_rect.right, self.comparison_button.right + 8)
        height = self.comparison_button.bottom + 8
        if self.comparison_panel is not None:
            width += COMPARISON_WIDTH
            height = max(height, COMPARISON_HEIGHT)
        self.screen = pygame.display.set_mode((width, height))
        self.grid_surface = self.screen.subsurface(self.grid_rect)

    def setFont(self, fontSize=14):
        self.font = pygame.font.SysFont(None, fontSize)
        self.status_font = pygame.font.SysFont(None, 19)
        self.comparison_font = pygame.font.SysFont("arial", 14)
        self.comparison_title_font = pygame.font.SysFont("arial", 23, bold=True)

    def setInk(self, fillColor='black'):
        width = height = self.canvas_size
        self.ink = pygame.Surface(size=(width, height)).convert()
        self.ink.fill(fillColor)
        self.tolerance_cell = pygame.Surface((self.pixel_scale, self.pixel_scale), pygame.SRCALPHA)
        self.tolerance_cell.fill(TOLERANCE_RGBA)

    def setClock(self):
        self.clock = pygame.time.Clock()

    def convertToCanvasPos(self, screenPos):
        if not self.grid_rect.collidepoint(screenPos):
            return None

        x, y = screenPos
        return (
            (x - self.grid_rect.left) // self.pixel_scale,
            (y - self.grid_rect.top) // self.pixel_scale,
        )

    def showMatrix(self):
        for row in self.canvas_matrix:
            print(row)

    def measureCanvas(self):
        measurements = measure_canvas(self.canvas_matrix)
        if measurements is None:
            self.center_range = range(0)
        else:
            columns = measurements["center_region"]
            self.center_range = range(columns[0], columns[-1] + 1)
        return measurements

    def oneOrZero(self):
        measurements = self.measureCanvas()
        if measurements is None:
            return None

        print(f"center_range={self.center_range}")
        print(f"count_filled_px={measurements['filled_pixels']}")
        print(f"count_filled_px_center={measurements['center_filled_pixels']}")
        return 'one' if measurements["center_filled_ratio"] > 0.5 else 'zero'

    def saveExample(self, answer, *, evaluation=False):
        self.updateMatrix()
        measurements = self.measureCanvas()
        if measurements is None:
            print(f"Цифра {answer}: холст пуст, пример не сохранён.")
            return

        try:
            destination = save_example(self.canvas_matrix, answer, None if evaluation else measurements)
        except OSError as error:
            print(f"Цифра {answer}: ошибка сохранения примера: {error}", file=sys.stderr)
            return

        self.clearCanvas()
        if not evaluation and self.comparison_panel is not None:
            self.references, self.skipped_references = load_references(self.canvas_size)
        print(f"Цифра {answer}: пример сохранён в {destination}. Холст очищен.")

    def loadExample(self, path):
        try:
            if not path:
                raise ValueError("Укажите путь к JSON.")
            self.example_matrix = load_example_matrix(path, self.canvas_size)
        except (OSError, ValueError, RuntimeError) as error:
            if isinstance(error, OSError):
                self.example_error = f"Не удалось открыть файл ({error.strerror or error})."
            else:
                self.example_error = f"Ошибка загрузки. {error}"
            print(f"Ошибка загрузки {path}: {error}", file=sys.stderr)
            return

        self.example_offset = (0, 0)
        self.example_path_input = None
        self.example_error = None
        pygame.key.stop_text_input()
        print(f"Образец загружен из {path}.")

    def moveExample(self):
        if self.example_matrix is None:
            print("Пример цифры не загружен")
            return

        self.updateMatrix()
        offset = alignment_offset(self.canvas_matrix, self.example_matrix)
        if offset is None:
            print("Для выравнивания нужны закрашенные пиксели в рисунке и эталоне.")
            return

        self.example_offset = offset

    def getPixelColorRGB(self, screenCoord):
        px_color = self.screen.get_at(screenCoord)
        px_color_rgb = (px_color.r, px_color.g, px_color.b)
        return px_color_rgb

    def createTextSquare(self, square, pixelColor):
        text = '0' if pixelColor == BLACK_RGB else '1'
        text_color = WHITE_RGB if pixelColor == BLACK_RGB else BLACK_RGB
        text_surface = self.font.render(text, True, text_color)
        text_rect = text_surface.get_rect(center=square.center)
        return text_surface, text_rect

    def updateMatrix(self):
        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                self.canvas_matrix[row][column] = int(self.ink.get_at((column, row))[:3] == WHITE_RGB)

    def renderAxisLabels(self):
        label_center = self.pixel_scale // 2
        for index in range(self.canvas_size):
            label = self.font.render(str(index), True, WHITE_RGB)
            cell_center = (index + 1) * self.pixel_scale + label_center
            self.screen.blit(label, label.get_rect(center=(cell_center, label_center)))
            self.screen.blit(label, label.get_rect(center=(label_center, cell_center)))

    def renderGrid(self):
        drawing_pixels = filled_pixels(self.canvas_matrix)
        drawing_neighborhood = pixel_neighborhood(drawing_pixels) if self.with_tolerance else None
        example = self.example_matrix
        offset = self.example_offset
        if example is None and self.with_tolerance and self.best_reference is not None:
            example = self.best_reference
            offset = alignment_offset(self.canvas_matrix, example)

        reference_pixels = filled_pixels(example, offset) if example is not None else set()
        if example is not None and drawing_neighborhood is None:
            reference_pixels = {
                (x, y) for x, y in reference_pixels
                if 0 <= x < self.canvas_size and 0 <= y < self.canvas_size
            }

        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                left = self.grid_rect.left + column * self.pixel_scale
                top = self.grid_rect.top + row * self.pixel_scale
                square = pygame.Rect(left, top, self.pixel_scale, self.pixel_scale)

                position = (column, row)
                drawn = position in drawing_pixels
                near = drawing_neighborhood is not None and position in drawing_neighborhood
                px_color_rgb = WHITE_RGB if drawn else BLACK_RGB
                if position in reference_pixels:
                    px_color_rgb = NEAR_MATCH_RGB if near else EXAMPLE_RGB
                    if drawn:
                        px_color_rgb = OVERLAP_RGB
                    pygame.draw.rect(self.screen, px_color_rgb, square)
                elif near and not drawn:
                    self.screen.blit(self.tolerance_cell, square)
                elif example is None and column in self.center_range:
                    center_color = DARK_BLUE_RGB if px_color_rgb == BLACK_RGB else BLUE_RGB
                    pygame.draw.rect(self.screen, center_color, square)

                text_surface, text_rect = self.createTextSquare(square, px_color_rgb)
                self.screen.blit(text_surface, text_rect)

                pygame.draw.rect(self.screen, GREY_RGB, square, width=1)

        if example is not None and self.center_range:
            center_rect = pygame.Rect(
                self.grid_rect.left + self.center_range.start * self.pixel_scale,
                self.grid_rect.top,
                len(self.center_range) * self.pixel_scale,
                self.grid_rect.height,
            )
            pygame.draw.rect(self.screen, BLUE_RGB, center_rect, width=2)

        if example is not None:
            if drawing_neighborhood is not None:
                return tolerant_pixel_similarity(drawing_pixels, reference_pixels, drawing_neighborhood)
            return exact_pixel_similarity(drawing_pixels, reference_pixels)

    def renderStatus(self, similarity):
        hint = "F2 — ввести путь к JSON · Можно перетащить файл в окно"
        detail = "P — точное сравнение" if self.with_tolerance else "P — допуск в 1 клетку"
        if self.example_path_input is not None:
            hint = "Путь к JSON без кавычек · Enter — открыть · Esc — отменить"
            if self.example_path_input:
                detail = self.example_path_input + "|"
            else:
                detail = "|  Например, referrence/1/example_1.json или /путь/к/файлу.json"
        elif similarity is not None:
            if self.example_matrix is not None:
                hint = "F2 — открыть JSON · C — выровнять · Esc — убрать · " + detail
            else:
                hint = "На холсте лучший эталон из рейтинга · " + detail
            legend = (
                "серый — допуск · бледно-зелёный — совпадение с допуском"
                if self.with_tolerance else
                "белый — рисунок · оранжевый — образец · зелёный — совпадение"
            )
            detail = f"Сходство: {similarity:.1f}% · {legend}"

        self.screen.set_clip((0, self.grid_rect.bottom, self.grid_rect.right, STATUS_HEIGHT))
        self.screen.blit(
            self.status_font.render(self.example_error or hint, True, WHITE_RGB),
            (8, self.grid_rect.bottom + 5),
        )
        line = self.status_font.render(detail, True, WHITE_RGB)
        left = min(8, self.grid_rect.right - 8 - line.get_width())
        self.screen.blit(line, (left, self.grid_rect.bottom + 27))
        self.screen.set_clip(None)

    def toggleComparison(self):
        if self.comparison_panel is None:
            self.references, self.skipped_references = load_references(self.canvas_size)
            height = max(self.comparison_button.bottom + 8, COMPARISON_HEIGHT)
            self.comparison_panel = pygame.Surface((COMPARISON_WIDTH, height))
            self.comparison_dirty = True
        else:
            self.comparison_panel = None
            self.best_reference = None
            self.references = []
        self.resizeScreen()

    def updateComparison(self):
        matches = rank_references(self.canvas_matrix, self.references, with_tolerance=self.with_tolerance)
        self.best_reference = matches[0][2] if matches else None
        panel = self.comparison_panel
        panel.fill((22, 27, 38))
        muted = (176, 190, 210)
        panel.blit(self.comparison_title_font.render("Топ-10 эталонов", True, WHITE_RGB), (16, 16))
        mode = "Допуск 1 клетка" if self.with_tolerance else "Точное сравнение"
        subtitle = f"{mode} · P · Эталонов: {len(self.references)}"
        panel.blit(self.comparison_font.render(subtitle, True, muted), (16, 49))

        if not self.references or matches is None:
            message = (
                "Нет подходящих эталонов в referrence/"
                if not self.references else "Нарисуйте цифру на холсте"
            )
            panel.blit(self.comparison_font.render(message, True, WHITE_RGB), (16, MATCH_LIST_TOP))

        for place, (score, path, matrix) in enumerate(matches or (), start=1):
            top = MATCH_LIST_TOP + (place - 1) * MATCH_ROW_HEIGHT
            card = pygame.Rect(16, top, COMPARISON_WIDTH - 32, MATCH_ROW_HEIGHT - 5)
            pygame.draw.rect(panel, DARK_BLUE_RGB, card, border_radius=6)

            thumbnail = pygame.Surface((self.canvas_size, self.canvas_size))
            for row, pixels in enumerate(matrix):
                for column, pixel in enumerate(pixels):
                    if pixel:
                        thumbnail.set_at((column, row), WHITE_RGB)
            panel.blit(pygame.transform.scale(thumbnail, (45, 45)), (24, top + 6))
            panel.blit(
                self.comparison_font.render(f"{place}.   {score:.1f}%", True, BLUE_RGB),
                (80, top + 8),
            )
            label = self.comparison_font.render(path, True, WHITE_RGB)
            panel.blit(label, (80, top + 30), (0, 0, card.right - 88, label.get_height()))

        if self.skipped_references:
            message = f"Пропущено эталонов · {self.skipped_references}"
            panel.blit(
                self.comparison_font.render(message, True, muted),
                (16, panel.get_height() - 24),
            )

    def renderComparison(self):
        label = "Сравнить · F3"
        if self.comparison_panel is not None:
            self.screen.blit(self.comparison_panel, (self.screen.get_width() - COMPARISON_WIDTH, 0))
            label = "Скрыть топ · F3"

        color = BLUE_RGB if self.comparison_button.collidepoint(pygame.mouse.get_pos()) else DARK_BLUE_RGB
        text_color = BLACK_RGB if color == BLUE_RGB else WHITE_RGB
        pygame.draw.rect(self.screen, color, self.comparison_button, border_radius=5)
        text = self.comparison_font.render(label, True, text_color)
        self.screen.blit(text, text.get_rect(center=self.comparison_button.center))
        shortcuts = self.comparison_font.render("R + цифра — эталон · E + цифра — тест", True, WHITE_RGB)
        shortcut_position = (self.comparison_button.right + 12, self.comparison_button.centery)
        self.screen.blit(shortcuts, shortcuts.get_rect(midleft=shortcut_position))

    def loop(self):
        save_keys = set()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type == pygame.DROPFILE:
                    self.loadExample(event.file)

                elif event.type == pygame.WINDOWFOCUSLOST:
                    save_keys.clear()

                elif event.type == pygame.KEYUP:
                    save_keys.discard(event.key)

                elif self.example_path_input is not None:
                    if event.type == pygame.TEXTINPUT:
                        self.example_path_input += event.text
                        self.example_error = None
                    elif event.type == pygame.KEYDOWN:
                        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            self.loadExample(self.example_path_input.strip())
                        elif event.key == pygame.K_BACKSPACE:
                            self.example_path_input = self.example_path_input[:-1]
                            self.example_error = None
                        elif event.key == pygame.K_ESCAPE:
                            self.example_path_input = None
                            self.example_error = None
                            pygame.key.stop_text_input()
                    continue

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F2:
                        save_keys.clear()
                        self.example_path_input = ""
                        self.example_error = None
                        self.last_pos = None
                        pygame.key.start_text_input()

                    elif event.key == pygame.K_F3:
                        self.toggleComparison()

                    elif event.key == pygame.K_p:
                        self.with_tolerance = not self.with_tolerance
                        self.comparison_dirty = True

                    elif event.key == pygame.K_ESCAPE:
                        self.example_matrix = None
                        self.example_error = None

                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.updateMatrix()
                        self.showMatrix()
                        digit = self.oneOrZero()
                        if digit is not None:
                            print(f'---------------{digit}---------------')

                    elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                        self.clearCanvas()

                    # Английская C
                    elif event.key == pygame.K_c:
                        self.moveExample()

                    elif event.key in (pygame.K_r, pygame.K_e):
                        save_keys.add(event.key)

                    elif len(save_keys) == 1:
                        if pygame.K_0 <= event.key <= pygame.K_9:
                            self.saveExample(event.key - pygame.K_0, evaluation=pygame.K_e in save_keys)
                        elif event.key in KEYPAD_DIGITS:
                            self.saveExample(KEYPAD_DIGITS.index(event.key), evaluation=pygame.K_e in save_keys)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.comparison_button.collidepoint(event.pos):
                        self.last_pos = None
                        self.toggleComparison()
                        continue
                    self.last_pos = self.convertToCanvasPos(event.pos)
                    if self.last_pos is not None:
                        self.ink.set_at(self.last_pos, 'white')
                        self.comparison_dirty = True

                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.last_pos = None

                if event.type == pygame.MOUSEMOTION and event.buttons[0]:
                    current_pos = self.convertToCanvasPos(event.pos)
                    if current_pos is not None:
                        start_pos = self.last_pos if self.last_pos is not None else current_pos
                        pygame.draw.line(self.ink, 'white', start_pos, current_pos, width=1)
                        self.comparison_dirty = True
                    self.last_pos = current_pos

            if self.comparison_dirty:
                self.updateMatrix()
                if self.comparison_panel is not None:
                    self.updateComparison()
                self.comparison_dirty = False

            self.screen.fill(GREY_RGB)
            pygame.transform.scale(self.ink, self.grid_rect.size, self.grid_surface)

            self.renderAxisLabels()
            similarity = self.renderGrid()
            self.renderStatus(similarity)
            self.renderComparison()
            pygame.display.flip()

            self.clock.tick(60)


def main():
    drawDigit = DrawDigit()
    drawDigit.init()
    drawDigit.loop()


if __name__ == "__main__":
    main()
