import pygame
import sys

pygame.init()

CANVAS_SIZE = 28
PIXEL_SCALE = 25
SCREEN_WIDTH = CANVAS_SIZE * PIXEL_SCALE
SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE
BLACK_RGB = (0, 0, 0)
WHITE_RGB = (255, 255, 255)
GREY_RGB = (72, 72, 72)

canvas_matrix = [[0 for _ in range(CANVAS_SIZE)] for _ in range(CANVAS_SIZE)]

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Рисование в Pygame")

font = pygame.font.SysFont(None, 14)

ink = pygame.Surface((CANVAS_SIZE, CANVAS_SIZE)).convert()
ink.fill('black')
clock = pygame.time.Clock()
last_pos = None


def canvas_position(screen_position):
    x, y = screen_position
    return x // PIXEL_SCALE, y // PIXEL_SCALE


def show_matrix(matrix):
    for row in matrix:
        print(row)


def define_feature_pos(matrix):
    xLeft, xRight = None, None

    for row in range(CANVAS_SIZE):
        for column in range(CANVAS_SIZE):
            if canvas_matrix[row][column] == 1:
                if xLeft is None or xRight is None:
                    xLeft = xRight = column

                xLeft = column if column < xLeft else xLeft
                xRight = column if column > xRight else xRight

    print(f"xLeft={xLeft}, xRight={xRight}")
    centerPos = (xLeft + xRight) // 2
    return centerPos


def one_or_zero():
    centerPos = define_feature_pos(canvas_matrix)
    center_range = range(centerPos - 2, centerPos + 2) # Берем не четко центр, а диапазон в 4 центральных пикселей
    print(f"center_range={center_range}")
    count_filled_px = sum(sum(row) for row in canvas_matrix)
    print(f"count_filled_px={count_filled_px}")

    count_filled_px_center = 0
    for row in range(CANVAS_SIZE):
        for column in range(CANVAS_SIZE):
            if column in center_range:
                count_filled_px_center += canvas_matrix[row][column]
    print(f"count_filled_px_center={count_filled_px_center}")

    return 'one' if count_filled_px_center > count_filled_px * 0.5 else 'zero'


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                show_matrix(canvas_matrix)
                print(f'---------------{one_or_zero()}---------------')

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            last_pos = canvas_position(event.pos)
            ink.set_at(last_pos, 'white')

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            last_pos = None

        if event.type == pygame.MOUSEMOTION and last_pos is not None:
            current_pos = canvas_position(event.pos)
            pygame.draw.line(ink, 'white', last_pos, current_pos, width=1)
            last_pos = current_pos

    pygame.transform.scale(ink, screen.get_size(), screen)

    for pixel_x_pos in range(CANVAS_SIZE):
        for pixel_y_pos in range(CANVAS_SIZE):
            coord = (pixel_x_pos * PIXEL_SCALE, pixel_y_pos * PIXEL_SCALE)
            square = pygame.Rect(coord[0], coord[1], PIXEL_SCALE, PIXEL_SCALE)

            px_color = screen.get_at(coord)
            px_color_rgb = (px_color.r, px_color.g, px_color.b)
            text_surface = font.render(
                str(0 if px_color_rgb == BLACK_RGB else 1), True, 
                WHITE_RGB if px_color_rgb == BLACK_RGB else BLACK_RGB
            )
            text_rect = text_surface.get_rect(center=square.center)

            canvas_matrix[pixel_y_pos][pixel_x_pos] = 0 if px_color_rgb == BLACK_RGB else 1

            pygame.draw.rect(screen, GREY_RGB, square, width=1)
            screen.blit(text_surface, text_rect)

    pygame.display.flip()
    clock.tick(60)
