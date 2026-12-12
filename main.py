import pygame
import sys

pygame.init()

CANVAS_SIZE = 28
PIXEL_SCALE = 25
SCREEN_WIDTH = CANVAS_SIZE * PIXEL_SCALE
SCREEN_HEIGHT = CANVAS_SIZE * PIXEL_SCALE

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Рисование в Pygame")

ink = pygame.Surface((CANVAS_SIZE, CANVAS_SIZE)).convert()
ink.fill('black')
clock = pygame.time.Clock()
last_pos = None


def canvas_position(screen_position):
    x, y = screen_position
    return x // PIXEL_SCALE, y // PIXEL_SCALE


while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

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
    pygame.display.flip()
    clock.tick(60)
