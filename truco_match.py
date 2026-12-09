"""Cena da mesa 2v2 com sinais e reações. O motor mantém o estado da partida."""

import pygame

from core.truco.bots import BotDecision
from core.truco.cards import Card, CardSuit
from core.truco.engine import TrucoEngine
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import MatchPhase, SeatPosition
from data.tables import build_table_players
from scenes.manager import Scene, SceneContext, SceneManager
from ui.truco_signals import CREAM, GOLD, INK, TrucoSignals

NAMES = {
    SeatPosition.TOP: (640, 38),
    SeatPosition.LEFT: (166, 271),
    SeatPosition.RIGHT: (1114, 271),
    SeatPosition.BOTTOM: (640, 552),
}
HANDS = {
    SeatPosition.TOP: (640, 218),
    SeatPosition.LEFT: (166, 202),
    SeatPosition.RIGHT: (1114, 202),
    SeatPosition.BOTTOM: (640, 627),
}
PLAYS = {
    SeatPosition.TOP: (640, 316),
    SeatPosition.LEFT: (547, 363),
    SeatPosition.RIGHT: (733, 363),
    SeatPosition.BOTTOM: (640, 428),
}
SUITS = {
    CardSuit.DIAMONDS: 'Ouros',
    CardSuit.SPADES: 'Espadas',
    CardSuit.HEARTS: 'Copas',
    CardSuit.CLUBS: 'Paus',
}


class TrucoScene(Scene):
    """Base da mesa para integrar o layout e os turnos das issues 19 e 20."""

    def __init__(self, manager: SceneManager) -> None:
        """Prepara a cena após a inicialização do Pygame."""
        super().__init__(manager)
        self.engine: TrucoEngine = PaulistaTrucoEngine()
        self.signals = TrucoSignals()
        self.title = pygame.font.Font(None, 34)
        self.small = pygame.font.Font(None, 22)

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Aceita um motor em context['engine'] e preserva a mesa ao voltar do inventário."""
        context = context or {}
        engine = context.get('engine')
        table_id = context.get('table_id')
        if engine is None and isinstance(table_id, str):
            engine = PaulistaTrucoEngine(players=build_table_players(table_id))
        if engine is not None and engine is not self.engine:
            if not isinstance(engine, TrucoEngine):
                raise TypeError('A mesa precisa de um TrucoEngine.')
            self.engine = engine
            self.signals = TrucoSignals()

    def on_exit(self) -> None:
        """Mantém a partida em memória durante a troca de cena."""

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Encaminha o clique e as teclas F1 a F4 ao painel."""
        for event in events:
            self.signals.handle_event(event, self.engine)

    def on_bot_action(self, player_id: str, decision: BotDecision) -> None:
        """Mostra a decisão depois de o controlador de turnos aplicá-la ao motor."""
        self.signals.on_bot_action(self.engine.get_state(), player_id, decision)

    def update(self, dt: float) -> None:
        """Lê as falas públicas do estado e avança os temporizadores."""
        self.signals.update(dt, self.engine.get_state())

    def _card(self, surface: pygame.Surface, pos: tuple[int, int], card: Card | None) -> None:
        x, y = pos
        rect = pygame.Rect(0, 0, 66, 90)
        rect.center = pos
        pygame.draw.rect(surface, INK, rect.move(0, 4), border_radius=7)
        pygame.draw.rect(surface, CREAM, rect, border_radius=7)
        if card is None:
            pygame.draw.rect(surface, (140, 50, 45), rect.inflate(-6, -6), border_radius=5)
            pygame.draw.rect(surface, GOLD, rect.inflate(-14, -14), 1, border_radius=3)
            points = [(x, y - 18), (x + 13, y), (x, y + 18), (x - 13, y)]
            pygame.draw.polygon(surface, GOLD, points, 2)
            pygame.draw.circle(surface, GOLD, pos, 4)
            return
        red = card.suit in (CardSuit.HEARTS, CardSuit.DIAMONDS)
        ink = (166, 42, 35) if red else INK
        rank = self.title.render(card.rank.value, True, ink)
        suit = self.small.render(SUITS[card.suit], True, ink)
        surface.blit(rank, rank.get_rect(center=(x, y - 11)))
        surface.blit(suit, suit.get_rect(center=(x, y + 15)))

    def draw(self, surface: pygame.Surface) -> None:
        """Reserva o centro para a vaza e desenha as pistas por último."""
        state = self.engine.get_state()
        hand = state.round_state
        surface.fill((32, 28, 25))
        table = pygame.Rect(321, 115, 638, 412)
        pygame.draw.rect(surface, (100, 60, 35), table, border_radius=148)
        pygame.draw.rect(surface, (23, 82, 64), table.inflate(-20, -20), border_radius=138)
        pygame.draw.rect(surface, (148, 159, 99), table.inflate(-38, -38), 1, border_radius=129)

        scores = state.scores
        surface.blit(self.small.render('O BAR DO TRUCO', True, GOLD), (32, 30))
        score = f'Nós  {scores.team_a}    x    {scores.team_b}  Eles'
        surface.blit(self.title.render(score, True, CREAM), (32, 58))
        bet = hand.bet
        value = (
            f'Pedido de {bet.pending_value}'
            if bet.awaiting_response
            else f'Vale {bet.current_value}'
        )
        info = f'Mão {hand.hand_number}    /    Vaza {hand.trick_number}    /    {value}'
        header = self.small.render(info, True, GOLD)
        surface.blit(header, header.get_rect(topright=(1248, 32)))
        if hand.vira and hand.manilha_rank:
            self._card(surface, (413, 335), hand.vira)
            for y, label in [(272, 'VIRA'), (401, f'Manilha   {hand.manilha_rank.value}')]:
                text = self.small.render(label, True, CREAM)
                surface.blit(text, text.get_rect(center=(413, y)))

        for player in state.players:
            name = self.title.render(player.name, True, CREAM)
            surface.blit(name, name.get_rect(center=NAMES[player.seat]))
            x, y = HANDS[player.seat]
            show = player.is_human and not hand.is_iron_hand
            if state.phase == MatchPhase.AWAITING_HAND_OF_ELEVEN and state.scores.team_a == 11:
                show = show or player.seat == SeatPosition.TOP
            gap = 80 if show else 39
            for i, card in enumerate(player.hand):
                center = x + (2 * i - len(player.hand) + 1) * gap // 2, y
                self._card(surface, center, card if show else None)
        for play in hand.table_cards:
            self._card(surface, PLAYS[state.get_player(play.player_id).seat], play.card)
        self.signals.draw(surface, state)
