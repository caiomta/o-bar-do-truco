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

Controles:
- Avançar fala: `Espaço`, `Enter` ou clique esquerdo na caixa de diálogo / botão *Avançar*.
- Pular o diálogo inteiro: `Esc` ou botão *Pular >>*.

Ao terminar (ou pular), a cena decide o destino nesta ordem:
1. `next_state` (+ `next_context`) recebidos em `on_enter`;
2. `proxima_cena` definida no JSON do roteiro;
3. `manager.go_back()`, se houver cena anterior.
"""

from __future__ import annotations

import colorsys
import zlib
from dataclasses import dataclass

import pygame

from core.settings import SCREEN_HEIGHT, SCREEN_WIDTH
from data.dialogues.dialogue_loader import DialogueLine, DialogueScript, load_dialogue
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.assets_loader import PORTRAITS, AssetLoader
from ui.theme import (
    COLOR_DIALOGUE_BG,
    COLOR_DIALOGUE_BORDER,
    COLOR_DIALOGUE_BOX,
    COLOR_DIALOGUE_BUTTON,
    COLOR_DIALOGUE_BUTTON_HOVER,
    COLOR_DIALOGUE_HINT,
    COLOR_DIALOGUE_SPEAKER,
    COLOR_TEXT,
    ColorRGB,
)

BOX_MARGIN = 40
BOX_HEIGHT = 220
BOX_PADDING = 20
PORTRAIT_SIZE = 180
PORTRAIT_RADIUS = 8
TEXT_BOTTOM_GAP = 8
ELLIPSIS = '…'
BUTTON_SIZE = (140, 40)
SKIP_BUTTON_SIZE = (150, 44)

HINT_TEXT = 'Clique ou pressione [Espaço/Enter] para continuar'
ADVANCE_KEYS = (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
SKIP_KEYS = (pygame.K_ESCAPE,)


@dataclass(frozen=True, slots=True)
class DialogueLayout:
    """Retângulos da interface, calculados a partir do tamanho da tela."""

    box: pygame.Rect
    portrait: pygame.Rect
    text_area: pygame.Rect
    advance_button: pygame.Rect
    skip_button: pygame.Rect

    @classmethod
    def for_size(cls, width: int, height: int) -> DialogueLayout:
        """Calcula a posição de cada elemento para uma tela `width` x `height`.

        Args:
            width: Largura da tela, em pixels.
            height: Altura da tela, em pixels.

        Returns:
            Layout com caixa, retrato, área de texto e botões.
        """
        box = pygame.Rect(
            BOX_MARGIN,
            height - BOX_HEIGHT - BOX_MARGIN,
            width - 2 * BOX_MARGIN,
            BOX_HEIGHT,
        )
        portrait = pygame.Rect(
            box.x + BOX_PADDING, box.y + BOX_PADDING, PORTRAIT_SIZE, PORTRAIT_SIZE
        )
        text_x = portrait.right + BOX_PADDING
        text_area = pygame.Rect(
            text_x,
            box.y + BOX_PADDING,
            box.right - BOX_PADDING - text_x,
            box.height - 2 * BOX_PADDING,
        )
        advance_button = pygame.Rect((0, 0), BUTTON_SIZE)
        advance_button.bottomright = (box.right - BOX_PADDING, box.bottom - BOX_PADDING)
        skip_button = pygame.Rect((0, 0), SKIP_BUTTON_SIZE)
        skip_button.bottomright = (box.right, box.y - 12)
        return cls(box, portrait, text_area, advance_button, skip_button)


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


def speaker_color(speaker: str) -> ColorRGB:
    """Gera uma cor fixa para cada personagem, usada no avatar placeholder.

    Args:
        speaker: Nome do personagem.

    Returns:
        Cor RGB; o mesmo nome sempre gera a mesma cor.
    """
    hue = (zlib.crc32(speaker.encode('utf-8')) % 360) / 360
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.45, 0.65)
    return (round(red * 255), round(green * 255), round(blue * 255))


def speaker_initials(speaker: str) -> str:
    """Retorna até duas iniciais do nome, ignorando títulos como `Sr.`.

    Args:
        speaker: Nome do personagem.

    Returns:
        Iniciais em maiúsculas (ex.: `'Sr. Ovudo Dumpty'` -> `'OD'`).
    """
    words = [word for word in speaker.split() if not word.endswith('.')] or speaker.split()
    return ''.join(word[0] for word in words[:2]).upper()


def fit_lines(
    lines: list[str], max_lines: int, font: pygame.font.Font, max_width: int
) -> list[str]:
    """Limita o texto a `max_lines` linhas, terminando com reticências se cortar.

    Args:
        lines: Linhas já quebradas por `wrap_text`.
        max_lines: Quantas linhas cabem acima da dica e do botão *Avançar*.
        font: Fonte usada para medir a largura da última linha.
        max_width: Largura máxima de cada linha, em pixels.

    Returns:
        As linhas que cabem; a última recebe `…` quando há texto cortado.
    """
    if max_lines <= 0:
        return []
    if len(lines) <= max_lines:
        return lines
    visible = lines[:max_lines]
    last = visible[-1].rstrip()
    while last and font.size(f'{last}{ELLIPSIS}')[0] > max_width:
        last = last[:-1].rstrip()
    visible[-1] = f'{last}{ELLIPSIS}'
    return visible


def _round_corners(image: pygame.Surface, radius: int) -> pygame.Surface:
    """Recorta os cantos de `image` para acompanhar a moldura arredondada."""
    result = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    result.blit(image, (0, 0))
    mask = pygame.Surface(image.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    result.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return result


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
        self.layout = DialogueLayout.for_size(SCREEN_WIDTH, SCREEN_HEIGHT)
        self._next_state: SceneState | None = None
        self._script_state: SceneState | None = None
        self._next_context: SceneContext = {}
        self._portraits: dict[tuple[str, str | None, str | None], pygame.Surface] = {}
        self.assets = AssetLoader()
        self._font_speaker = pygame.font.Font(None, 40)
        self._font_text = pygame.font.Font(None, 32)
        self._font_hint = pygame.font.Font(None, 24)
        self._font_button = pygame.font.Font(None, 28)
        self._font_initials = pygame.font.Font(None, 96)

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
        """Avança com `Espaço`/`Enter`/clique na caixa e pula com `Esc`/botão *Pular*.

        Args:
            events: Eventos do quadro atual.
        """
        for event in events:
            if self.finished:
                return
            if event.type == pygame.KEYDOWN:
                if event.key in SKIP_KEYS:
                    self.skip()
                elif event.key in ADVANCE_KEYS:
                    self.advance()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.layout.skip_button.collidepoint(event.pos):
                    self.skip()
                elif self.layout.box.collidepoint(event.pos):
                    self.advance()

    def update(self, dt: float) -> None:
        """Sem animações: as falas só mudam por ação do jogador.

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

    def skip(self) -> None:
        """Pula as falas restantes e vai direto para a cena de destino."""
        if self.script is None or self.finished:
            return
        self._finish()

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha retrato, nome, texto da fala, dica de controles e botões.

        Args:
            surface: Superfície principal (1280x720).
        """
        surface.fill(COLOR_DIALOGUE_BG)
        line = self.current_line
        if line is None or self.script is None:
            return

        self.layout = DialogueLayout.for_size(*surface.get_size())
        layout = self.layout
        mouse = pygame.mouse.get_pos()

        pygame.draw.rect(surface, COLOR_DIALOGUE_BOX, layout.box, border_radius=12)
        pygame.draw.rect(surface, COLOR_DIALOGUE_BORDER, layout.box, 2, border_radius=12)

        surface.blit(self._portrait_for(line), layout.portrait)
        pygame.draw.rect(
            surface, COLOR_DIALOGUE_BORDER, layout.portrait, 2, border_radius=PORTRAIT_RADIUS
        )

        text = layout.text_area
        speaker = self._font_speaker.render(line.speaker, True, COLOR_DIALOGUE_SPEAKER)
        surface.blit(speaker, text.topleft)

        y = text.y + 44
        line_height = self._font_text.get_linesize()
        max_lines = max(1, (layout.advance_button.top - TEXT_BOTTOM_GAP - y) // line_height)
        wrapped = wrap_text(line.text, self._font_text, text.width)
        for text_line in fit_lines(wrapped, max_lines, self._font_text, text.width):
            surface.blit(self._font_text.render(text_line, True, COLOR_TEXT), (text.x, y))
            y += line_height

        hint = self._font_hint.render(HINT_TEXT, True, COLOR_DIALOGUE_HINT)
        surface.blit(hint, hint.get_rect(midleft=(text.x, layout.advance_button.centery)))

        progress = self._font_hint.render(
            f'{self.index + 1}/{len(self.script.lines)}', True, COLOR_DIALOGUE_HINT
        )
        surface.blit(
            progress,
            progress.get_rect(
                midright=(layout.advance_button.x - 16, layout.advance_button.centery)
            ),
        )

        is_last = self.index + 1 == len(self.script.lines)
        self._draw_button(surface, layout.advance_button, 'Fim' if is_last else 'Avançar', mouse)
        self._draw_button(surface, layout.skip_button, 'Pular >>', mouse)

    def _draw_button(
        self, surface: pygame.Surface, rect: pygame.Rect, label: str, mouse: tuple[int, int]
    ) -> None:
        """Desenha um botão com destaque quando o mouse está sobre ele."""
        color = COLOR_DIALOGUE_BUTTON_HOVER if rect.collidepoint(mouse) else COLOR_DIALOGUE_BUTTON
        pygame.draw.rect(surface, color, rect, border_radius=8)
        pygame.draw.rect(surface, COLOR_DIALOGUE_BORDER, rect, 2, border_radius=8)
        text = self._font_button.render(label, True, COLOR_TEXT)
        surface.blit(text, text.get_rect(center=rect.center))

    def _portrait_for(self, line: DialogueLine) -> pygame.Surface:
        """Retorna o retrato da fala com cantos arredondados, ou um placeholder.

        O retrato vem do `AssetLoader` (`<retrato>_<expressao>` e depois `<retrato>`).
        Sem retrato, desenha um avatar colorido com as iniciais e o nome da expressão.
        """
        key = (line.speaker, line.portrait, line.expression)
        if key not in self._portraits:
            image = self._load_portrait(line)
            portrait = image if image is not None else self._placeholder(line)
            self._portraits[key] = _round_corners(portrait, PORTRAIT_RADIUS)
        return self._portraits[key]

    def _load_portrait(self, line: DialogueLine) -> pygame.Surface | None:
        """Carrega o retrato da fala pelo `AssetLoader`, ou `None` se não houver."""
        if line.portrait is None:
            return None
        has_expression = line.expression is not None and self.assets.has_image(
            PORTRAITS, f'{line.portrait}_{line.expression}'
        )
        if not has_expression and not self.assets.has_image(PORTRAITS, line.portrait):
            return None
        return self.assets.portrait(line.portrait, line.expression, size=self.layout.portrait.size)

    def _placeholder(self, line: DialogueLine) -> pygame.Surface:
        """Gera um avatar com a cor do personagem, as iniciais e a expressão."""
        portrait = pygame.Surface(self.layout.portrait.size)
        portrait.fill(speaker_color(line.speaker))
        initials = self._font_initials.render(speaker_initials(line.speaker), True, COLOR_TEXT)
        center = portrait.get_rect().center
        portrait.blit(initials, initials.get_rect(center=center))
        if line.expression is not None:
            label = self._font_hint.render(line.expression, True, COLOR_TEXT)
            bottom = portrait.get_rect().midbottom
            portrait.blit(label, label.get_rect(midbottom=(bottom[0], bottom[1] - 10)))
        return portrait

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
