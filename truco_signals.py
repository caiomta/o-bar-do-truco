"""sinais do jogador e pistas públicas dos bots na mesa de Truco."""

from dataclasses import dataclass

import pygame

from core.truco.bots import BotArchetype, BotState, PartnerSignal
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

##### cada região reserva espaço fora das mãos, retratos e controles.
BUBBLE_ANCHORS = {
    SeatPosition.TOP: (470, 186),
    SeatPosition.LEFT: (120, 171),
    SeatPosition.RIGHT: (1160, 171),
}
PROFILE_ANCHORS = {
    SeatPosition.LEFT: (120, 350),
    SeatPosition.RIGHT: (1160, 350),
}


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
    label = {
        BotArchetype.AGGRESSIVE: 'Agressivo',
        BotArchetype.CALCULATING: 'Calculista',
        BotArchetype.CHAOTIC: 'Caótico',
        BotArchetype.BOSS: 'Chefe',
    }.get(bot.archetype, '')
    level = bot.drunk_level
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
    text = text[:width]
    while text and font.size(text + '...')[0] > width:
        text = text[:-1]
    return text.rstrip() + '...'


class TrucoSignals:
    """Painel reutilizável. As posições podem acompanhar o layout da cena."""

    def __init__(self) -> None:
        """Cria o painel abaixo da mesa, no canto esquerdo."""
        self.panel = pygame.Rect(16, 548, 220, 147)
        self.buttons = {
            signal: pygame.Rect(self.panel.x + 8, self.panel.y + 29 + 28 * i, 204, 25)
            for i, signal in enumerate(SIGNALS)
        }
        self.small = pygame.font.Font(None, 22)
        self.profile_font = pygame.font.Font(None, 20)
        self.hover: PartnerSignal | None = None
        self.bubbles: dict[SeatPosition, Bubble] = {}
        self._seen: dict[str, tuple[str, str]] = {}
        self._hand: int | None = None

    def _at(self, pos: tuple[int, int]) -> PartnerSignal | None:
        return next((s for s, rect in self.buttons.items() if rect.collidepoint(pos)), None)

    def handle_event(self, event: pygame.event.Event, engine: TrucoEngine) -> bool:
        """Consome somente entradas de sinal válidas e deixa os demais controles livres."""
        if event.type == pygame.MOUSEMOTION:
            self.hover = self._at(event.pos)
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
        updated = engine.send_signal(human.player_id, signal)
        self.update(0, updated)
        partner = next(player for player in updated.players if player.seat is SeatPosition.TOP)
        if partner.bot_state is not None and partner.bot_state.last_speech:
            self.bubbles.setdefault(partner.seat, Bubble()).show(partner.bot_state.last_speech, '')
        return True

    def update(self, dt: float, state: MatchState) -> None:
        """Avança os relógios em segundos. Uma fala persistente não reinicia o balão."""
        if self._hand != state.round_state.hand_number:
            self.bubbles.clear()
            self._hand = state.round_state.hand_number
            self._seen.clear()
        for seat, bubble in list(self.bubbles.items()):
            bubble.tick(dt)
            if not bubble.speech and not bubble.tell:
                del self.bubbles[seat]

        for player in state.players:
            bot = player.bot_state
            if bot is None:
                continue
            current = (bot.last_speech or '', bot.tell or '')
            previous = self._seen.get(player.player_id, ('', ''))
            self._seen[player.player_id] = current
            speech = current[0] if current[0] != previous[0] else ''
            tell = current[1] if current[1] != previous[1] else ''
            if speech or tell:
                self.bubbles.setdefault(player.seat, Bubble()).show(speech, tell)

    def on_bot_turn(self, before: MatchState, after: MatchState) -> None:
        """Captura as pistas e sinaliza pedidos de aposta sem uma nova fala."""
        self.update(0, after)
        if before.phase is not MatchPhase.PLAYING:
            return
        pending_value = after.round_state.bet.pending_value
        if after.phase is not MatchPhase.AWAITING_TRUCO_RESPONSE or pending_value is None:
            return

        previous = before.current_player
        current = after.get_player(previous.player_id)
        if current.bot_state is None or previous.bot_state is None:
            return
        if current.bot_state.last_speech != previous.bot_state.last_speech:
            return
        message = 'Truco!' if pending_value == 3 else f'Vale {pending_value}!'
        self.bubbles.setdefault(current.seat, Bubble()).show(message, '')

    def reset(self) -> None:
        """Limpa as pistas ao iniciar ou sair de uma partida."""
        self.hover = None
        self.bubbles.clear()
        self._seen.clear()
        self._hand = None

    def draw(self, surface: pygame.Surface, state: MatchState) -> None:
        """Desenha botões, confirmação no topo, etiquetas e balões fora do centro."""
        enabled = state.phase in ACTIVE and state.human_player is not None
        active = state.round_state.last_signal if enabled else None
        pygame.draw.rect(surface, COLOR_HUD_BG, self.panel, border_radius=8)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, self.panel, width=1, border_radius=8)
        title = self.small.render('SINAIS DE TRUCO', True, COLOR_TEXT_HIGHLIGHT)
        surface.blit(title, (self.panel.x + 12, self.panel.y + 7))
        for i, (signal, rect) in enumerate(self.buttons.items(), 1):
            selected = signal == active
            hovered = enabled and signal == self.hover
            bg = COLOR_HUD_BUTTON_HOVER if hovered or selected else COLOR_HUD_BUTTON
            fg = COLOR_TEXT if enabled else COLOR_TEXT_MUTED
            border = COLOR_TEXT_HINT if selected else COLOR_HUD_BORDER
            pygame.draw.rect(surface, bg, rect, border_radius=5)
            if enabled:
                pygame.draw.rect(surface, border, rect, width=1, border_radius=5)
            key = self.small.render(f'F{i}', True, COLOR_TEXT_HIGHLIGHT if enabled else fg)
            label = self.small.render(SIGNALS[signal], True, fg)
            surface.blit(key, key.get_rect(center=(rect.x + 20, rect.centery)))
            surface.blit(label, label.get_rect(midleft=(rect.x + 40, rect.centery)))

        for player in state.players:
            if player.bot_state is None:
                continue
            if player.seat in PROFILE_ANCHORS:
                text = self.profile_font.render(_profile(player.bot_state), True, COLOR_TEXT_MUTED)
                box = text.get_rect(center=PROFILE_ANCHORS[player.seat])
                pygame.draw.rect(surface, COLOR_HUD_BG, box.inflate(12, 6), border_radius=5)
                surface.blit(text, box)
            if bubble := self.bubbles.get(player.seat):
                self._draw_bubble(surface, *BUBBLE_ANCHORS[player.seat], bubble)

    def _draw_bubble(self, surface: pygame.Surface, x: int, y: int, bubble: Bubble) -> None:
        lines = []
        if bubble.speech:
            speech = _fit(self.small, bubble.speech, 194)
            lines.append(self.small.render(speech, True, COLOR_TEXT))
        if bubble.tell:
            gesture = _fit(self.small, f'* {bubble.tell} *', 194)
            lines.append(self.small.render(gesture, True, COLOR_TEXT_HINT))
        if not lines:
            return
        box = pygame.Rect(0, y, max(line.get_width() for line in lines) + 20, 10 + 20 * len(lines))
        box.centerx = x
        box.clamp_ip(surface.get_rect())
        pygame.draw.rect(surface, COLOR_HUD_BG, box, border_radius=7)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, box, width=1, border_radius=7)
        for i, line in enumerate(lines):
            surface.blit(line, line.get_rect(center=(box.centerx, box.y + 15 + i * 20)))
