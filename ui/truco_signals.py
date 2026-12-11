"""Sinais do jogador e pistas públicas dos bots na mesa de Truco."""

from dataclasses import dataclass

import pygame

from core.settings import SCREEN_WIDTH
from core.truco.bots import BotActionType, BotDecision, BotRole, BotState, PartnerSignal
from core.truco.engine import TrucoEngine
from core.truco.states import MatchPhase, MatchState, SeatPosition
from ui.theme import (
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_HUD_BUTTON,
    COLOR_HUD_BUTTON_HOVER,
    COLOR_TEXT,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_HINT,
    COLOR_TEXT_MUTED,
    COLOR_TRUCO_EMPTY_SLOT,
    ColorRGB,
)

SIGNALS = {
    PartnerSignal.WIN_FIRST: 'Faz a primeira!',
    PartnerSignal.HOLD_WEAK: 'Segura / Tô fraco',
    PartnerSignal.CAN_TRUCO: 'Pode trucar!',
    PartnerSignal.HAVE_MANILHA: 'Tenho manilha!',
}
KEYS = (pygame.K_F1, pygame.K_F2, pygame.K_F3, pygame.K_F4)
ACTIVE = {
    MatchPhase.PLAYING,
    MatchPhase.AWAITING_TRUCO_RESPONSE,
    MatchPhase.AWAITING_HAND_OF_ELEVEN,
}
DURATION = 2.5

# balão de fala (sem equivalente no tema)
BUBBLE_BG: ColorRGB = (255, 243, 207)
BUBBLE_TEXT: ColorRGB = (24, 34, 32)
BUBBLE_TELL: ColorRGB = (124, 63, 31)
BUBBLE_MAX_TEXT = 216
BUBBLE_MAX_LINES = 2
BUBBLE_LINE_GAP = 4
BUBBLE_PADDING_X = 12
BUBBLE_PADDING_Y = 8
SCREEN_MARGIN = 6

# painel 2x2 no canto inferior esquerdo, livre entre a mão do rival da esquerda
# (até y=465) e o retrato do Gartô (a partir de x=420)
PANEL_ORIGIN = (16, 548)
PANEL_SIZE = (384, 120)
BUTTON_SIZE = (177, 34)

# Centro da etiqueta de cada assento. O parceiro fica à direita das cartas dele
# (HAND_CENTERS[TOP] = (640, 140)) e os rivais, logo acima do retrato.
DEFAULT_ANCHORS = {
    SeatPosition.TOP: (880, 112),
    SeatPosition.LEFT: (120, 230),
    SeatPosition.RIGHT: (1160, 230),
}
# Nos assentos laterais o balão sobe, para não cobrir retrato e cartas.
BUBBLE_ABOVE = {SeatPosition.LEFT, SeatPosition.RIGHT}


@dataclass
class Bubble:
    """Fala e gesto de um assento, com tempo independente dos outros bots."""

    speech: str = ''
    tell: str = ''
    speech_time: float = 0
    tell_time: float = 0

    def show(self, speech: str, tell: str) -> None:
        """Uma pista nova não prolonga a outra."""
        if speech:
            self.speech = speech
            self.speech_time = DURATION
        if tell:
            self.tell = tell
            self.tell_time = DURATION

    def tick(self, dt: float) -> None:
        """Retira cada linha quando seus 2,5 segundos terminam."""
        self.speech_time -= dt
        self.tell_time -= dt
        if self.speech_time <= 0:
            self.speech = ''
        if self.tell_time <= 0:
            self.tell = ''


def _profile(bot: BotState) -> str:
    style = getattr(bot, 'archetype', None)
    key = getattr(style, 'name', str(style)).upper()
    label = {
        'AGGRESSIVE': 'Agressivo',
        'CALCULATING': 'Calculista',
        'CHAOTIC': 'Caótico',
        'BOSS': 'Chefe',
    }.get(key, 'Chefe' if bot.role == BotRole.BOSS else '')
    level = getattr(bot, 'drunk_level', None)
    if level is None:
        return label
    if level == 0:
        drink = 'Sóbrio'
    elif level < 0.34:
        drink = 'Bebedeira leve'
    elif level < 0.67:
        drink = 'Bebedeira média'
    else:
        drink = 'Bebedeira alta'
    return '  /  '.join(filter(None, (label, drink)))


def _fit(font: pygame.font.Font, text: str, width: int) -> str:
    text = ' '.join(text.split())
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + '...')[0] > width:
        text = text[:-1]
    return text.rstrip() + '...'


def _wrap(
    font: pygame.font.Font, text: str, width: int, max_lines: int = BUBBLE_MAX_LINES
) -> list[str]:
    """Quebra texto em até `max_lines` linhas dentro de `width`, truncando só a última."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = ''
    for index, word in enumerate(words):
        candidate = f'{current} {word}' if current else word
        if font.size(candidate)[0] <= width:
            current = candidate
            continue
        if len(lines) + 1 >= max_lines:
            remaining = ' '.join((current, *words[index:])) if current else ' '.join(words[index:])
            lines.append(_fit(font, remaining, width))
            return lines
        if current:
            lines.append(current)
            current = word
        else:
            lines.append(_fit(font, word, width))
            current = ''
    if current:
        lines.append(_fit(font, current, width))
    return lines


def _clamp_x(rect: pygame.Rect) -> pygame.Rect:
    """Mantém o retângulo dentro da largura da tela."""
    rect.left = max(SCREEN_MARGIN, min(rect.left, SCREEN_WIDTH - SCREEN_MARGIN - rect.width))
    return rect


class TrucoSignals:
    """Painel de sinais ao parceiro, etiquetas e balões dos bots na `TrucoScene`."""

    def __init__(
        self,
        origin: tuple[int, int] = PANEL_ORIGIN,
        anchors: dict[SeatPosition, tuple[int, int]] | None = None,
    ) -> None:
        """Cria o painel no canto inferior esquerdo por padrão."""
        self.anchors = DEFAULT_ANCHORS if anchors is None else anchors
        self.panel = pygame.Rect(origin, PANEL_SIZE)
        width, height = BUTTON_SIZE
        self.buttons = {
            signal: pygame.Rect(
                origin[0] + 10 + (i % 2) * (width + 10),
                origin[1] + 32 + (i // 2) * (height + 8),
                width,
                height,
            )
            for i, signal in enumerate(SIGNALS)
        }
        self.font = pygame.font.SysFont('arial', 17, bold=True)
        self.small = pygame.font.SysFont('arial', 15, bold=True)
        self.hover: PartnerSignal | None = None
        self.bubbles: dict[SeatPosition, Bubble] = {}
        self._seen: dict[str, tuple[str, str]] = {}
        self._hand: int | None = None

    def reset(self) -> None:
        """Esquece balões e falas vistas ao trocar de partida."""
        self.hover = None
        self.bubbles.clear()
        self._seen.clear()
        self._hand = None

    def _at(self, pos: tuple[int, int]) -> PartnerSignal | None:
        return next((s for s, rect in self.buttons.items() if rect.collidepoint(pos)), None)

    def handle_event(self, event: pygame.event.Event, engine: TrucoEngine) -> bool:
        """Envia o sinal escolhido (F1-F4 ou clique) e diz se o evento foi consumido."""
        if event.type == pygame.MOUSEMOTION:
            self.hover = self._at(event.pos)
            return False
        if event.type == pygame.KEYDOWN and event.key in KEYS:
            signal = tuple(SIGNALS)[KEYS.index(event.key)]
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            signal = self._at(event.pos)
        else:
            return False
        state = engine.get_state()
        human = state.human_player
        if signal is None or human is None or state.phase not in ACTIVE:
            return False
        engine.send_signal(human.player_id, signal)
        return True

    def update(self, dt: float, state: MatchState) -> None:
        """Avança os relógios em segundos. Uma fala persistente não reinicia o balão."""
        if self._hand != state.round_state.hand_number:
            self.bubbles.clear()
            self._hand = state.round_state.hand_number
        for seat, bubble in list(self.bubbles.items()):
            bubble.tick(dt)
            if not bubble.speech and not bubble.tell:
                del self.bubbles[seat]

        for player in state.players:
            bot = player.bot_state
            if bot is None:
                continue
            current = (bot.last_speech or '', getattr(bot, 'tell', None) or '')
            previous = self._seen.get(player.player_id, ('', ''))
            self._seen[player.player_id] = current
            speech = current[0] if current[0] != previous[0] else ''
            tell = current[1] if current[1] != previous[1] else ''
            if speech or tell:
                self.bubbles.setdefault(player.seat, Bubble()).show(speech, tell)

    def on_bot_action(self, state: MatchState, player_id: str, decision: BotDecision) -> None:
        """Recebe uma ação já aplicada, inclusive falas repetidas e apostas sem texto."""
        player = state.get_player(player_id)
        bot = player.bot_state
        if bot is None:
            return
        previous = self._seen.get(player_id, ('', ''))
        self.update(0, state)
        speech, tell = self._seen[player_id]
        # um tique que continua no estado do bot não é novidade: não reexibir
        new_tell = decision.tell or (tell if tell != previous[1] else '')
        value = state.round_state.bet.pending_value
        calls = {
            BotActionType.REQUEST_TRUCO: f'Vale {value}!' if value and value > 3 else 'Truco!',
            BotActionType.ACCEPT_TRUCO: 'Aceito!',
            BotActionType.FOLD_TRUCO: 'Corro!',
            BotActionType.RAISE_TRUCO: f'Vale {value}!' if value else 'Aumento!',
        }
        line = (
            decision.speech
            or (speech if speech != previous[0] else '')
            or calls.get(decision.action, '')
        )
        if line or new_tell:
            self.bubbles.setdefault(player.seat, Bubble()).show(line, new_tell)

    def draw(self, surface: pygame.Surface, state: MatchState) -> None:
        """Desenha botões, confirmação do parceiro, etiquetas e balões dos bots."""
        enabled = state.phase in ACTIVE and state.human_player is not None
        active = state.round_state.last_signal if enabled else None
        pygame.draw.rect(surface, COLOR_HUD_BG, self.panel, border_radius=10)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, self.panel, 1, border_radius=10)
        title = self.small.render('SINAIS AO PARCEIRO', True, COLOR_TEXT_HIGHLIGHT)
        surface.blit(title, (self.panel.x + 12, self.panel.y + 8))
        for i, (signal, rect) in enumerate(self.buttons.items(), 1):
            selected = signal == active
            if selected:
                bg = COLOR_TEXT_HINT
            elif enabled and signal == self.hover:
                bg = COLOR_HUD_BUTTON_HOVER
            elif enabled:
                bg = COLOR_HUD_BUTTON
            else:
                bg = COLOR_TRUCO_EMPTY_SLOT
            fg = BUBBLE_TEXT if selected else COLOR_TEXT if enabled else COLOR_TEXT_MUTED
            key_color = BUBBLE_TEXT if selected else COLOR_TEXT_HIGHLIGHT if enabled else fg
            pygame.draw.rect(surface, bg, rect, border_radius=6)
            key = self.small.render(f'F{i}', True, key_color)
            label = self.small.render(_fit(self.small, SIGNALS[signal], rect.width - 40), True, fg)
            surface.blit(key, key.get_rect(center=(rect.x + 17, rect.centery)))
            surface.blit(label, label.get_rect(midleft=(rect.x + 34, rect.centery)))

        for player in state.players:
            if player.bot_state is None or player.seat not in self.anchors:
                continue
            x, y = self.anchors[player.seat]
            if player.seat == SeatPosition.TOP:
                tag = f'Sinal recebido  /  {SIGNALS[active]}' if active else ''
            else:
                tag = _profile(player.bot_state)
            if tag:
                color = COLOR_TEXT_HINT if player.seat == SeatPosition.TOP else COLOR_TEXT_HIGHLIGHT
                text = self.small.render(tag, True, color)
                box = text.get_rect(center=(x, y))
                frame = _clamp_x(box.inflate(20, 8))
                box.center = frame.center
                pygame.draw.rect(surface, COLOR_HUD_BG, frame, border_radius=10)
                surface.blit(text, box)
            if bubble := self.bubbles.get(player.seat):
                above = player.seat in BUBBLE_ABOVE
                self._draw_bubble(surface, x, y - 18 if above else y + 18, bubble, above=above)

    def _draw_bubble(
        self, surface: pygame.Surface, x: int, y: int, bubble: Bubble, *, above: bool
    ) -> None:
        """Balão com ponta em `(x, y)`, acima ou abaixo dela, sempre dentro da tela."""
        lines: list[pygame.Surface] = []
        if bubble.speech:
            for chunk in _wrap(self.font, bubble.speech, BUBBLE_MAX_TEXT):
                lines.append(self.font.render(chunk, True, BUBBLE_TEXT))
        if bubble.tell:
            for chunk in _wrap(self.small, f'* {bubble.tell} *', BUBBLE_MAX_TEXT):
                lines.append(self.small.render(chunk, True, BUBBLE_TELL))
        if not lines:
            return
        width = max(line.get_width() for line in lines) + BUBBLE_PADDING_X * 2
        height = (
            sum(line.get_height() for line in lines)
            + BUBBLE_LINE_GAP * (len(lines) - 1)
            + BUBBLE_PADDING_Y * 2
        )
        box = pygame.Rect(0, 0, width, height)
        box.centerx = x
        if above:
            box.bottom = y - 8
            tip = [(x - 8, box.bottom), (x, y), (x + 8, box.bottom)]
        else:
            box.top = y + 8
            tip = [(x - 8, box.top), (x, y), (x + 8, box.top)]
        _clamp_x(box)
        pygame.draw.polygon(surface, BUBBLE_BG, tip)
        pygame.draw.rect(surface, BUBBLE_BG, box, border_radius=10)
        cursor_y = box.top + BUBBLE_PADDING_Y
        for line in lines:
            surface.blit(line, line.get_rect(midtop=(box.centerx, cursor_y)))
            cursor_y += line.get_height() + BUBBLE_LINE_GAP
