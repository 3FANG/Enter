import pygame
import sys

pygame.init()

SCREEN_WIDTH = 700
SCREEN_HEIGHT = 700

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Рисование в Pygame")

isMouseDown = False
last_pos = None

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN:
            isMouseDown = True
            last_pos = event.pos

        if event.type == pygame.MOUSEBUTTONUP:
            isMouseDown = False

        if event.type == pygame.MOUSEMOTION and isMouseDown:
            print(f"MOUSEMOTION; {event.pos}; last_pos={last_pos}")
            if last_pos:
                pygame.draw.line(screen, 'white', start_pos=last_pos, end_pos=event.pos, width=1)
            last_pos = event.pos

    pygame.display.flip()