"""Ponto de entrada do jogo."""

import pygame

pygame.init()

WIDTH, HEIGHT = 1280, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('O Bar do Truco')
clock = pygame.time.Clock()

running = True
while running:
    dt = clock.tick(60) / 1000

    # Events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Update

    # Draw
    screen.fill((255, 255, 255))
    pygame.display.flip()

pygame.quit()
