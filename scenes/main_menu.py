"""Menu inicial e navegação por botões para o fluxo do jogo."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from core.settings import SCREEN_HEIGHT, SCREEN_WIDTH
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.theme import (
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_HUD_BUTTON,
    COLOR_HUD_BUTTON_HOVER,
    COLOR_SHADOW,
    COLOR_TEXT,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_MUTED,
)

LINES_TOP = 200
LINE_STEP = 30
BUTTONS_MIN_TOP = 330
BUTTONS_GAP = 30
BUTTON_STEP = 82


class OptionsScene(Scene):
    """Base para telas com título, linhas de texto e opções navegáveis."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa a tela sem opções e carrega as fontes.

        Args:
            manager: Gerenciador de cenas que controla esta tela.
        """
        super().__init__(manager)
        self.title = ''
        self.lines: tuple[str, ...] = ()
        self.options: tuple[tuple[str, Callable[[], None]], ...] = ()
        self.selected = 0
        self._title_font = pygame.font.Font(None, 86)
        self._body_font = pygame.font.Font(None, 32)
        self._hint_font = pygame.font.Font(None, 25)

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Seleciona a primeira opção ao entrar na tela.

        Args:
            context: Dados opcionais da transição (não utilizados).
        """
        self.selected = 0

    def on_exit(self) -> None:
        """Nada a liberar ao sair da tela."""

    def update(self, dt: float) -> None:
        """Tela estática: nada a atualizar por quadro.

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """

    def start_campaign(self) -> None:
        """Zera o progresso, reseta o mapa e inicia a campanha pela introdução."""
        self.game_state.reset()
        self.manager.reset_scene(SceneState.BAR_MAP)
        self.manager.change_scene(SceneState.CUTSCENE, {'dialogue_id': 'introducao'})

    def _button_rect(self, index: int) -> pygame.Rect:
        """Retângulo do botão da opção na posição `index`.

        Os botões começam em `BUTTONS_MIN_TOP` ou logo abaixo da última linha de
        texto, o que for mais baixo, para nunca sobrepor as instruções.
        """
        last_line_bottom = LINES_TOP + LINE_STEP * max(len(self.lines) - 1, 0) + LINE_STEP // 2
        top = max(BUTTONS_MIN_TOP, last_line_bottom + BUTTONS_GAP)
        return pygame.Rect(SCREEN_WIDTH // 2 - 230, top + index * BUTTON_STEP, 460, 64)

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Navega pelas opções com setas e mouse e confirma com Enter ou clique.

        Args:
            events: Eventos do Pygame capturados no quadro atual.
        """
        if not self.options:
            return
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_DOWN:
                    self.selected = (self.selected + 1) % len(self.options)
                elif event.key == pygame.K_UP:
                    self.selected = (self.selected - 1) % len(self.options)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.options[self.selected][1]()
                    return
            elif event.type == pygame.MOUSEMOTION or (
                event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            ):
                for index, (_, action) in enumerate(self.options):
                    if self._button_rect(index).collidepoint(event.pos):
                        self.selected = index
                        if event.type == pygame.MOUSEBUTTONDOWN:
                            action()
                            return
                        break

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha título, linhas de texto, botões e a dica de controles.

        Args:
            surface: Superfície principal da tela.
        """
        surface.fill(COLOR_HUD_BG)
        self._draw_text(surface, self.title, self._title_font, 125, COLOR_SHADOW, offset=3)
        self._draw_text(surface, self.title, self._title_font, 125, COLOR_TEXT_HIGHLIGHT)
        pygame.draw.line(
            surface,
            COLOR_HUD_BORDER,
            (SCREEN_WIDTH // 2 - 180, 175),
            (SCREEN_WIDTH // 2 + 180, 175),
            width=2,
        )
        for index, line in enumerate(self.lines):
            y = LINES_TOP + index * LINE_STEP
            self._draw_text(surface, line, self._body_font, y, COLOR_TEXT_MUTED)

        for index, (label, _) in enumerate(self.options):
            rect = self._button_rect(index)
            active = index == self.selected
            fill = COLOR_HUD_BUTTON_HOVER if active else COLOR_HUD_BUTTON
            border = COLOR_TEXT_HIGHLIGHT if active else COLOR_HUD_BORDER
            pygame.draw.rect(surface, fill, rect, border_radius=10)
            pygame.draw.rect(surface, border, rect, width=2, border_radius=10)
            self._draw_text(surface, label, self._body_font, rect.centery, COLOR_TEXT)

        self._draw_text(
            surface,
            'Setas ou mouse para navegar • Enter ou clique para confirmar',
            self._hint_font,
            SCREEN_HEIGHT - 115,
            COLOR_TEXT_MUTED,
        )

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        y: int,
        color: tuple[int, int, int],
        *,
        offset: int = 0,
    ) -> None:
        """Desenha um texto centralizado na horizontal, na altura `y`."""
        image = font.render(text, True, color)
        surface.blit(image, image.get_rect(center=(SCREEN_WIDTH // 2 + offset, y + offset)))


class MainMenuScene(OptionsScene):
    """Menu inicial com as opções Jogar, Controles / Como Jogar e Sair."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa o menu principal.

        Args:
            manager: Gerenciador de cenas que controla esta tela.
        """
        super().__init__(manager)
        self._showing_controls = False

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Abre o menu principal com a opção Jogar selecionada.

        Args:
            context: Dados opcionais da transição (não utilizados).
        """
        super().on_enter(context)
        self._showing_controls = False
        self.title = 'O Bar do Truco'
        self.lines = ('Três mesas, um desafio final e cinco mil reais de fiado.',)
        self.options = (
            ('Jogar', self.start_campaign),
            ('Controles / Como Jogar', self._show_controls),
            ('Sair', self._quit),
        )

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa os eventos do menu, aceitando `Esc` para voltar de *Como Jogar*.

        Args:
            events: Eventos do Pygame capturados no quadro atual.
        """
        if self._showing_controls and any(
            event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE for event in events
        ):
            self.on_enter()
            return
        super().handle_events(events)

    @staticmethod
    def _quit() -> None:
        """Encerra o jogo de forma limpa, pelo evento `QUIT` do loop principal."""
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    def _show_controls(self) -> None:
        """Troca o conteúdo da tela pelo resumo dos controles."""
        self._showing_controls = True
        self.title = 'Como Jogar'
        self.lines = (
            'Vença três mesas para desafiar o Sr. Ovudo Dumpty.',
            'Mapa: ande com WASD ou setas, ou clique no destino.',
            'Interagir: E, Enter ou clique.',
            'Diálogos: Espaço, Enter ou clique para avançar. Esc para pular.',
            'Truco: 1 a 3, ou setas + Enter/Espaço, ou clique para jogar a carta.',
            'Apostas: T pede Truco/6/9/12. A aceita, S sobe e C corre (A e C na Mão de 11).',
            'Sinais ao parceiro: F1 a F4 ou clique no painel de sinais.',
            'Inventário: I abre e fecha (Esc também fecha). Som: M liga e desliga.',
        )
        self.options = (('Voltar', self.on_enter),)
        self.selected = 0
