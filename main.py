import pygame
import sys


CANVAS_SIZE = 28
PIXEL_SCALE = 25
SCREEN_WIDTH = SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE
SCREEN_SIZE = CANVAS_SIZE * PIXEL_SCALE
BLACK_RGB = (0, 0, 0)
WHITE_RGB = (255, 255, 255)
GREY_RGB = (72, 72, 72)


class DrawDigit:
    def __init__(self, canvasSize=CANVAS_SIZE, screenSize=SCREEN_SIZE):
        self.canvas_size = canvasSize
        self.screen_size = screenSize
        self.canvas_matrix = None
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
        centerPos = (xLeft + xRight) // 2
        return centerPos

    def oneOrZero(self):
        centerPos = self.getCenterPos()
        center_range = range(centerPos - 2, centerPos + 2) # Берем не четко центр, а диапазон в 4 центральных пикселей
        print(f"center_range={center_range}")
        print(f"count_filled_px={self.filledPixelsCount}")

        count_filled_px_center = 0
        for row in range(self.canvas_size):
            for column in range(self.canvas_size):
                if column in center_range:
                    count_filled_px_center += self.canvas_matrix[row][column]
    
        print(f"count_filled_px_center={count_filled_px_center}")

        return 'one' if count_filled_px_center > self.filledPixelsCount * 0.5 else 'zero'

    def getPixelColorRGB(self, screenCoord):
        px_color = self.screen.get_at(screenCoord)
        px_color_rgb = (px_color.r, px_color.g, px_color.b)
        return px_color_rgb

    def drawSquare(self, x_y, size):
        x, y = x_y
        square = pygame.Rect(x, y, size, size)

    def renderGrid(self):
        scale = int(self.screen_size / self.canvas_size)
        
        for pixel_x_pos in range(self.canvas_size):
            for pixel_y_pos in range(self.canvas_size):
                coord = (pixel_x_pos * scale, pixel_y_pos * scale)
                square = pygame.Rect(coord[0], coord[1], scale, scale)

                px_color = self.screen.get_at(coord)
                px_color_rgb = (px_color.r, px_color.g, px_color.b)
                text_surface = self.font.render(
                    str(0 if px_color_rgb == BLACK_RGB else 1), True, 
                    WHITE_RGB if px_color_rgb == BLACK_RGB else BLACK_RGB
                )
                text_rect = text_surface.get_rect(center=square.center)

                self.canvas_matrix[pixel_y_pos][pixel_x_pos] = 0 if px_color_rgb == BLACK_RGB else 1

                pygame.draw.rect(self.screen, GREY_RGB, square, width=1)
                self.screen.blit(text_surface, text_rect)

    def loop(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.showMatrix()
                        print(f'---------------{self.oneOrZero()}---------------')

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