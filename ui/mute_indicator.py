"""Aviso visual de som desligado, desenhado pelo loop principal."""

from __future__ import annotations

import pygame

from ui.theme import COLOR_HUD_BG, COLOR_TEXT

MUTE_INDICATOR_TEXT = 'Som desligado [M]'


class MuteIndicator:
    """Desenha o aviso de mute no canto inferior direito, com a imagem em cache."""

    def __init__(self) -> None:
        """Deixa o aviso para ser criado só no primeiro desenho."""
        self._badge: pygame.Surface | None = None

    def _build_badge(self) -> pygame.Surface:
        """Renderiza uma única vez o texto e o fundo do aviso."""
        if not pygame.font.get_init():
            pygame.font.init()
        font = pygame.font.SysFont('arial', 16, bold=True)
        text = font.render(MUTE_INDICATOR_TEXT, True, COLOR_TEXT)
        badge = pygame.Surface((text.get_width() + 16, text.get_height() + 8), pygame.SRCALPHA)
        pygame.draw.rect(badge, COLOR_HUD_BG, badge.get_rect(), border_radius=6)
        badge.blit(text, (8, 4))
        return badge

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha o aviso na tela.

        Args:
            surface: Superfície principal da tela.
        """
        if self._badge is None:
            self._badge = self._build_badge()
        rect = self._badge.get_rect(bottomright=(surface.get_width() - 4, surface.get_height() - 6))
        surface.blit(self._badge, rect)
