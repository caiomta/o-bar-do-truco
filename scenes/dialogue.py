"""Cena de diálogos e cutscenes (`SceneState.CUTSCENE`).

Exemplo de uso a partir de outra cena:

.. code-block:: python

    self.manager.change_scene(
        SceneState.CUTSCENE,
        {
            'dialogue_id': 'introducao',
            'next_state': SceneState.TRUCO,  # opcional
            'next_context': {'table_id': 'mesa_1'},  # opcional
        },
    )

Ao terminar a última fala, a cena decide o destino nesta ordem:
1. `next_state` (+ `next_context`) recebidos em `on_enter`;
2. `proxima_cena` definida no JSON do roteiro;
3. `manager.go_back()`, se houver cena anterior.
"""

from __future__ import annotations

import pygame

from core.scene_manager import Scene, SceneContext, SceneManager, SceneState
from data.dialogues.dialogue_loader import DialogueLine, DialogueScript, load_dialogue

type ColorRGB = tuple[int, int, int]

# TODO(#44): mover estas cores para `ui/theme.py` quando a reorganização chegar na `main`.
COLOR_BACKGROUND: ColorRGB = (20, 16, 14)
COLOR_BOX: ColorRGB = (30, 25, 25)
COLOR_BOX_BORDER: ColorRGB = (230, 180, 90)
COLOR_SPEAKER: ColorRGB = (230, 180, 90)
COLOR_TEXT: ColorRGB = (255, 255, 255)
COLOR_HINT: ColorRGB = (170, 170, 170)

BOX_MARGIN = 40
BOX_HEIGHT = 200
BOX_PADDING = 24

ADVANCE_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Quebra `text` em linhas que cabem em `max_width` pixels com a fonte informada.

    Preserva quebras de linha explícitas presentes no roteiro.

    Args:
        text: Texto a ser quebrado.
        font: Fonte usada para medir a largura de cada linha.
        max_width: Largura máxima de cada linha, em pixels.

    Returns:
        Lista de linhas, na ordem de exibição.
    """
    lines: list[str] = []
    for paragraph in text.splitlines():
        words = paragraph.split()
        if not words:
            lines.append('')
            continue
        current = ''
        for word in words:
            candidate = f'{current} {word}'.strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
    return lines


class DialogueScene(Scene):
    """Exibe as falas de um roteiro JSON em sequência e segue para a próxima cena."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa a cena sem roteiro carregado.

        Args:
            manager: Gerenciador responsável pelas transições.
        """
        super().__init__(manager)
        self.script: DialogueScript | None = None
        self.index = 0
        self.finished = False
        self._next_state: SceneState | None = None
        self._script_state: SceneState | None = None
        self._next_context: SceneContext = {}
        self._font_speaker = pygame.font.Font(None, 40)
        self._font_text = pygame.font.Font(None, 32)
        self._font_hint = pygame.font.Font(None, 24)

    @property
    def current_line(self) -> DialogueLine | None:
        """Retorna a fala em exibição, ou `None` se o diálogo já terminou."""
        if self.script is None or self.finished:
            return None
        return self.script.lines[self.index]

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Carrega o roteiro indicado em `context['dialogue_id']` e reinicia a leitura.

        Args:
            context: Deve conter `dialogue_id` (str). Aceita também `next_state`
                (`SceneState` ou seu valor em texto) e `next_context` (dict).

        Raises:
            ValueError: Se `dialogue_id` estiver ausente ou algum campo tiver tipo errado.
        """
        context = context or {}
        dialogue_id = context.get('dialogue_id')
        if not isinstance(dialogue_id, str):
            raise ValueError('DialogueScene precisa de "dialogue_id" (str) no contexto.')

        next_context = context.get('next_context', {})
        if not isinstance(next_context, dict):
            raise ValueError('"next_context" precisa ser um dict.')

        self.script = load_dialogue(dialogue_id)
        self.index = 0
        self.finished = False
        self._next_state = _to_scene_state(context.get('next_state'))
        self._script_state = _to_scene_state(self.script.next_scene)
        self._next_context = dict(next_context)

    def on_exit(self) -> None:
        """Nada a liberar: o roteiro é recarregado no próximo `on_enter`."""

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Avança a fala com `Espaço`, `Enter` ou clique esquerdo.

        Args:
            events: Eventos do quadro atual.
        """
        for event in events:
            if self.finished:
                return
            pressed_key = event.type == pygame.KEYDOWN and event.key in ADVANCE_KEYS
            clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            if pressed_key or clicked:
                self.advance()

    def update(self, dt: float) -> None:
        """Sem animações por enquanto (efeito de digitação fica para a #17).

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """

    def advance(self) -> None:
        """Passa para a próxima fala ou encerra o diálogo após a última."""
        if self.script is None or self.finished:
            return
        if self.index + 1 < len(self.script.lines):
            self.index += 1
        else:
            self._finish()

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha a caixa de diálogo com o nome do personagem e o texto da fala.

        Args:
            surface: Superfície principal (1280x720).
        """
        surface.fill(COLOR_BACKGROUND)
        line = self.current_line
        if line is None or self.script is None:
            return

        width, height = surface.get_size()
        box = pygame.Rect(
            BOX_MARGIN,
            height - BOX_HEIGHT - BOX_MARGIN,
            width - 2 * BOX_MARGIN,
            BOX_HEIGHT,
        )
        pygame.draw.rect(surface, COLOR_BOX, box, border_radius=12)
        pygame.draw.rect(surface, COLOR_BOX_BORDER, box, 2, border_radius=12)

        x = box.x + BOX_PADDING
        speaker = self._font_speaker.render(line.speaker, True, COLOR_SPEAKER)
        surface.blit(speaker, (x, box.y + 18))

        y = box.y + 64
        for text_line in wrap_text(line.text, self._font_text, box.width - 2 * BOX_PADDING):
            surface.blit(self._font_text.render(text_line, True, COLOR_TEXT), (x, y))
            y += self._font_text.get_linesize()

        progress = f'{self.index + 1}/{len(self.script.lines)}'
        hint = self._font_hint.render(
            f'{progress}   Espaço / Enter / Clique para continuar', True, COLOR_HINT
        )
        surface.blit(hint, hint.get_rect(bottomright=(box.right - 16, box.bottom - 12)))

    def _finish(self) -> None:
        """Encerra o diálogo e troca para a cena de destino."""
        self.finished = True
        destination = self._next_state or self._script_state
        if destination is not None:
            self.manager.change_scene(destination, self._next_context)
            return

        if self.manager.previous_state is not None:
            self.manager.go_back(self._next_context)


def _to_scene_state(value: object) -> SceneState | None:
    """Converte `SceneState`, seu valor em texto ou `None` em `SceneState | None`.

    Raises:
        ValueError: Se o valor não corresponder a nenhum `SceneState`.
    """
    if value is None or isinstance(value, SceneState):
        return value
    if isinstance(value, str):
        try:
            return SceneState(value)
        except ValueError:
            valid = ', '.join(state.value for state in SceneState)
            raise ValueError(f'Cena de destino desconhecida: {value!r}. Use: {valid}.') from None
    raise ValueError(f'Cena de destino precisa ser SceneState ou texto, recebeu {value!r}.')
