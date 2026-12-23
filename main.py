import sys

import pygame

from digit_examples import measure_canvas, save_example


CANVAS_SIZE = 28
PIXEL_SCALE = 25
SCREEN_WIDTH = SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE
SCREEN_SIZE = CANVAS_SIZE * PIXEL_SCALE
BLACK_RGB = (0, 0, 0)
WHITE_RGB = (255, 255, 255)
GREY_RGB = (72, 72, 72)
BLUE_RGB = (112, 164, 243)
DARK_BLUE_RGB = (33, 44, 68)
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
        self.grid_surface = None
        self.canvas_matrix = None
        self.center_range = range(0)
        self.last_pos = None
        self.screen = None
        self.font = None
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

    def setScreen(self, caption="Рисование в Pygame"):
        pygame.init()
        self.screen = pygame.display.set_mode(size=(self.grid_rect.right, self.grid_rect.bottom))
        self.grid_surface = self.screen.subsurface(self.grid_rect)
        pygame.display.set_caption(caption)

    def setFont(self, fontSize=14):
        self.font = pygame.font.SysFont(None, fontSize)

    def setInk(self, fillColor='black'):
        width = height = self.canvas_size
        self.ink = pygame.Surface(size=(width, height)).convert()
        self.ink.fill(fillColor)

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

    def saveExample(self, answer):
        self.updateMatrix()
        measurements = self.measureCanvas()
        if measurements is None:
            print(f"Цифра {answer}: холст пуст, пример не сохранён.")
            return

        try:
            destination = save_example(self.canvas_matrix, answer, measurements)
        except OSError as error:
            print(f"Цифра {answer}: ошибка сохранения примера: {error}", file=sys.stderr)
            return

        self.clearCanvas()
        print(f"Цифра {answer}: пример сохранён в {destination}. Холст очищен.")

    def getPixelColorRGB(self, screenCoord):
        px_color = self.screen.get_at(screenCoord)
        px_color_rgb = (px_color.r, px_color.g, px_color.b)
        return px_color_rgb

    def getColor(self, position):
        px_color = self.screen.get_at(position)
        return px_color.r, px_color.g, px_color.b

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
        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                left = self.grid_rect.left + column * self.pixel_scale
                top = self.grid_rect.top + row * self.pixel_scale
                square = pygame.Rect(left, top, self.pixel_scale, self.pixel_scale)

                px_color_rgb = self.getColor(square.topleft)
                if column in self.center_range:
                    center_color = DARK_BLUE_RGB if px_color_rgb == BLACK_RGB else BLUE_RGB
                    pygame.draw.rect(self.screen, center_color, square)

                text_surface, text_rect = self.createTextSquare(square, px_color_rgb)
                self.screen.blit(text_surface, text_rect)

                pygame.draw.rect(self.screen, GREY_RGB, square, width=1)

    def loop(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.updateMatrix()
                        self.showMatrix()
                        digit = self.oneOrZero()
                        if digit is not None:
                            print(f'---------------{digit}---------------')

                    elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                        self.clearCanvas()

                    elif pygame.K_0 <= event.key <= pygame.K_9:
                        self.saveExample(event.key - pygame.K_0)

                    elif event.key in KEYPAD_DIGITS:
                        self.saveExample(KEYPAD_DIGITS.index(event.key))

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.last_pos = self.convertToCanvasPos(event.pos)
                    if self.last_pos is not None:
                        self.ink.set_at(self.last_pos, 'white')

                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.last_pos = None

                if event.type == pygame.MOUSEMOTION and event.buttons[0]:
                    current_pos = self.convertToCanvasPos(event.pos)
                    if current_pos is not None:
                        start_pos = self.last_pos if self.last_pos is not None else current_pos
                        pygame.draw.line(self.ink, 'white', start_pos, current_pos, width=1)
                    self.last_pos = current_pos

            self.screen.fill(GREY_RGB)
            pygame.transform.scale(self.ink, self.grid_rect.size, self.grid_surface)

            self.renderAxisLabels()
            self.renderGrid()
            pygame.display.flip()

            self.clock.tick(60)


def main():
    drawDigit = DrawDigit()
    drawDigit.init()
    drawDigit.loop()


if __name__ == "__main__":
    main()
