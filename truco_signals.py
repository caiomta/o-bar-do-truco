"""Sinais do jogador e pistas públicas dos bots na mesa de Truco."""

from dataclasses import dataclass

import pygame

from core.truco.bots import BotActionType, BotDecision, BotRole, BotState, PartnerSignal
from core.truco.engine import TrucoEngine
from core.truco.states import MatchPhase, MatchState, SeatPosition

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
INK = (24, 34, 32)
CREAM = (255, 243, 207)
GOLD = (255, 199, 92)
MINT = (151, 230, 190)

# Centro da linha de confirmação ou da etiqueta, logo abaixo do nome.
DEFAULT_ANCHORS = {
    SeatPosition.TOP: (640, 72),
    SeatPosition.LEFT: (166, 306),
    SeatPosition.RIGHT: (1114, 306),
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
    # Os campos da IA da issue 13 são opcionais nas versões anteriores do motor.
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
    text = text[:width]
    while text and font.size(text + '...')[0] > width:
        text = text[:-1]
    return text.rstrip() + '...'


class TrucoSignals:
    """Painel reutilizável. As posições podem acompanhar o layout da cena."""

    def __init__(
        self,
        origin: tuple[int, int] = (26, 482),
        anchors: dict[SeatPosition, tuple[int, int]] | None = None,
    ) -> None:
        """Cria o painel no canto inferior esquerdo por padrão."""
        self.anchors = DEFAULT_ANCHORS if anchors is None else anchors
        self.panel = pygame.Rect(*origin, 278, 212)
        self.buttons = {
            signal: pygame.Rect(origin[0] + 10, origin[1] + 40 + 41 * i, 258, 36)
            for i, signal in enumerate(SIGNALS)
        }
        self.font = pygame.font.Font(None, 26)
        self.small = pygame.font.Font(None, 22)
        self.hover = None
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
        engine.send_signal(human.player_id, signal)
        return True

    def update(self, dt: float, state: MatchState) -> None:
        """Avança os relógios em segundos. Uma fala persistente não reinicia o balão."""
        if self._hand != state.round_state.hand_number:
            self.bubbles.clear()
            self._hand = state.round_state.hand_number
            # O motor pode manter last_speech entre mãos. Não repetir a fala antiga.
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
        if line or tell:
            self.bubbles.setdefault(player.seat, Bubble()).show(line, tell)

    def draw(self, surface: pygame.Surface, state: MatchState) -> None:
        """Desenha botões, confirmação no topo, etiquetas e balões fora do centro."""
        enabled = state.phase in ACTIVE and state.human_player is not None
        active = state.round_state.last_signal if enabled else None
        pygame.draw.rect(surface, INK, self.panel, border_radius=12)
        title = self.small.render('SINAIS DE TRUCO', True, GOLD)
        surface.blit(title, (self.panel.x + 17, self.panel.y + 13))
        for i, (signal, rect) in enumerate(self.buttons.items(), 1):
            selected = signal == active
            hover = enabled and signal == self.hover
            bg = (53, 85, 74) if hover else (42, 59, 54)
            fg = CREAM if enabled else (154, 164, 158)
            pygame.draw.rect(surface, MINT if selected else bg, rect, border_radius=6)
            key = self.small.render(f'F{i}', True, INK if selected else GOLD if enabled else fg)
            label = self.font.render(SIGNALS[signal], True, INK if selected else fg)
            surface.blit(key, key.get_rect(center=(rect.x + 24, rect.centery)))
            surface.blit(label, label.get_rect(midleft=(rect.x + 49, rect.centery)))

        for player in state.players:
            if player.bot_state is None or player.seat not in self.anchors:
                continue
            x, y = self.anchors[player.seat]
            if player.seat == SeatPosition.TOP:
                tag = f'Sinal recebido  /  {SIGNALS[active]}' if active else ''
            else:
                tag = _profile(player.bot_state)
            if tag:
                text = self.small.render(
                    tag, True, MINT if player.seat == SeatPosition.TOP else GOLD
                )
                box = text.get_rect(center=(x, y))
                pygame.draw.rect(surface, INK, box.inflate(24, 10), border_radius=12)
                surface.blit(text, box)
            if bubble := self.bubbles.get(player.seat):
                self._draw_bubble(surface, x, y + 27, bubble)

    def _draw_bubble(self, surface: pygame.Surface, x: int, y: int, bubble: Bubble) -> None:
        lines = []
        if bubble.speech:
            lines.append(self.font.render(_fit(self.font, bubble.speech, 266), True, INK))
        if bubble.tell:
            gesture = _fit(self.small, f'* {bubble.tell} *', 266)
            lines.append(self.small.render(gesture, True, (124, 63, 31)))
        box = pygame.Rect(0, y, max(line.get_width() for line in lines) + 28, 17 + 24 * len(lines))
        box.centerx = x
        pygame.draw.polygon(surface, CREAM, [(x - 9, y), (x, y - 9), (x + 9, y)])
        pygame.draw.rect(surface, CREAM, box, border_radius=10)
        for i, line in enumerate(lines):
            surface.blit(line, line.get_rect(center=(x, y + 20 + i * 24)))
