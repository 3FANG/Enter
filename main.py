import pygame
import sys


CANVAS_SIZE = 28
PIXEL_SCALE = 25
SCREEN_WIDTH = SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE
SCREEN_SIZE = CANVAS_SIZE * PIXEL_SCALE
BLACK_RGB = (0, 0, 0)
WHITE_RGB = (255, 255, 255)
GREY_RGB = (72, 72, 72)
BLUE_RGB = (112, 164, 243)
DARK_BLUE_RGB = (33, 44, 68)


class DrawDigit:
    def __init__(self, canvasSize=CANVAS_SIZE, screenSize=SCREEN_SIZE):
        self.canvas_size = canvasSize
        self.screen_size = screenSize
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

    @property
    def filledPixelsCount(self):
        # Закрашенный пиксель - 1, незакрашенный - 0
        return sum(
            sum(row) for row in self.canvas_matrix
        )

    def setCanvasMatrix(self):
        self.canvas_matrix = [
            [0 for _ in range(self.canvas_size)] for _ in range(self.canvas_size)
        ]

    def setScreen(self, caption="Рисование в Pygame"):
        pygame.init()
        width = height = self.screen_size
        self.screen = pygame.display.set_mode(size=(width, height))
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
        x, y = screenPos
        scale = int(self.screen_size / self.canvas_size)
        return (x // scale, y // scale)

    def showMatrix(self):
        for row in self.canvas_matrix:
            print(row)

    def getCenterPos(self):
        xLeft, xRight = None, None

        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                if self.canvas_matrix[row][column] == 1:
                    if xLeft is None or xRight is None:
                        xLeft = xRight = column

                    xLeft = column if column < xLeft else xLeft
                    xRight = column if column > xRight else xRight

        print(f"xLeft={xLeft}, xRight={xRight}")
        if xLeft is None:
            return None

        centerPos = (xLeft + xRight) // 2
        return centerPos

    def oneOrZero(self):
        centerPos = self.getCenterPos()
        if centerPos is None:
            return None

        # Берем диапазон из пяти центральных столбцов.
        self.center_range = range(centerPos - 2, centerPos + 3)
        print(f"center_range={self.center_range}")
        print(f"count_filled_px={self.filledPixelsCount}")

        count_filled_px_center = 0
        for row in range(self.canvas_size):
            for column in self.center_range:
                count_filled_px_center += self.canvas_matrix[row][column]
    
        print(f"count_filled_px_center={count_filled_px_center}")

        return 'one' if count_filled_px_center > self.filledPixelsCount * 0.5 else 'zero'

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

    def renderGrid(self):
        pixel_scale = int(self.screen_size / self.canvas_size)
        
        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                y, x = row, column
                left, top = position = (x * pixel_scale, y * pixel_scale)
                square = pygame.Rect(left, top, pixel_scale, pixel_scale)

                px_color_rgb = self.getColor(position)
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

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.last_pos = self.convertToCanvasPos(event.pos)
                    self.ink.set_at(self.last_pos, 'white')

                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.last_pos = None

                if event.type == pygame.MOUSEMOTION and self.last_pos is not None:
                    current_pos = self.convertToCanvasPos(event.pos)
                    pygame.draw.line(self.ink, 'white', self.last_pos, current_pos, width=1)
                    self.last_pos = current_pos

            pygame.transform.scale(self.ink, self.screen.get_size(), self.screen)

            self.renderGrid()
            pygame.display.flip()

            self.clock.tick(60)


def main():
    drawDigit = DrawDigit()
    drawDigit.init()
    drawDigit.loop()


main()