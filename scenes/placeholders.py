"""Cenas placeholder para navegação entre estados antes das telas finais."""

from __future__ import annotations

import pygame

from core.settings import SCREEN_WIDTH
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.theme import (
    COLOR_PLACEHOLDER_BG,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_HINT,
    COLOR_TEXT_MUTED,
    ColorRGB,
)


class PlaceholderScene(Scene):
    """Cena temporária que exibe o estado, contexto recebido e teclas de navegação."""

    def __init__(
        self,
        manager: SceneManager,
        title: str,
        next_state: SceneState | None = None,
        background_color: ColorRGB = COLOR_PLACEHOLDER_BG,
    ) -> None:
        """Inicializa a cena placeholder com título e destino opcional.

        Args:
            manager: Instância do `SceneManager` responsável pelas transições.
            title: Título exibido no centro superior da tela.
            next_state: Estado opcional acionado ao pressionar `ENTER`.
            background_color: Cor de fundo RGB da cena.
        """
        super().__init__(manager)
        if not pygame.font.get_init():
            pygame.font.init()

        self._title: str = title
        self._next_state: SceneState | None = next_state
        self._background_color: ColorRGB = background_color
        self._context: SceneContext = {}
        self._title_font = pygame.font.SysFont('arial', 40, bold=True)
        self._body_font = pygame.font.SysFont('arial', 22)

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Armazena o contexto recebido na transição para exibição na tela.

        Args:
            context: Dicionário opcional com dados enviados pela cena anterior.
        """
        self._context = dict(context) if context is not None else {}

    def on_exit(self) -> None:
        """Executa limpeza leve ao sair da cena placeholder."""

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Permite voltar com `ESC` ou avançar com `ENTER` quando configurado.

        Args:
            events: Lista de eventos coletados pelo loop principal do Pygame.
        """
        for event in events:
            if event.type != pygame.KEYDOWN:
                continue
            if event.key == pygame.K_ESCAPE and self.manager.previous_state is not None:
                # a cutscene não pode ser reaberta sem `dialogue_id`: volta direto ao mapa
                if self.manager.previous_state is SceneState.CUTSCENE:
                    self.manager.change_scene(SceneState.BAR_MAP)
                else:
                    self.manager.go_back()
            elif event.key == pygame.K_RETURN and self._next_state is not None:
                self.manager.change_scene(self._next_state)

    def update(self, dt: float) -> None:
        """Mantém a assinatura do contrato de cena sem atualização contínua.

        Args:
            dt: Tempo decorrido desde o último frame, em segundos.
        """

    def draw(self, surface: pygame.Surface) -> None:
        """Renderiza título, dados de contexto recebidos e instruções de navegação.

        Args:
            surface: Superfície principal onde a cena será desenhada.
        """
        surface.fill(self._background_color)

        title_surf = self._title_font.render(self._title, True, COLOR_TEXT_HIGHLIGHT)
        title_rect = title_surf.get_rect(center=(SCREEN_WIDTH // 2, 180))
        surface.blit(title_surf, title_rect)

        context_text = f'Contexto recebido: {self._context}'
        ctx_surf = self._body_font.render(context_text, True, COLOR_TEXT_MUTED)
        ctx_rect = ctx_surf.get_rect(center=(SCREEN_WIDTH // 2, 280))
        surface.blit(ctx_surf, ctx_rect)

        actions: list[str] = []
        if self._next_state is not None:
            actions.append(f'[ENTER] Ir para {self._next_state.value}')
        if self.manager.previous_state is not None:
            actions.append('[ESC] Voltar')

        hint_surf = self._body_font.render('   |   '.join(actions), True, COLOR_TEXT_HINT)
        hint_rect = hint_surf.get_rect(center=(SCREEN_WIDTH // 2, 420))
        surface.blit(hint_surf, hint_rect)
