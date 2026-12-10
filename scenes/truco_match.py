"""Cena da mesa de Truco Paulista 2v2 (`SceneState.TRUCO`): layout em 1280x720.

Mostra o `MatchState` do `PaulistaTrucoEngine` em tempo real: as mãos dos quatro
assentos, a vira e a manilha, as cartas da vaza, o placar, o histórico das vazas e o
valor da aposta, além da Mão de 11, da Mão de Ferro e do aviso de fim de vaza/mão.

Esta cena só desenha o estado da partida. Jogar cartas, turnos dos bots e apostas
ficam com a #20; sinais para o parceiro, com a #21. Elas podem acessar o motor por
`TrucoScene.engine` e usar `TrucoScene.showing_trick_result` para aguardar o aviso
de fim de vaza antes da próxima jogada.

Exemplo de uso a partir do mapa ou de um diálogo:

.. code-block:: python

    self.manager.change_scene(SceneState.TRUCO, {'table_id': 'mesa_1'})
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from core.inventory import EffectResult
from core.settings import SCREEN_WIDTH
from core.truco.cards import Card
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import (
    WINNING_SCORE,
    MatchPhase,
    MatchState,
    PlayedCard,
    PlayerState,
    SeatPosition,
    TeamId,
    TrickOutcome,
)
from data.tables import TABLE_CONFIGS, build_table_players, get_table_config
from scenes.dialogue import speaker_color, speaker_initials
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.assets_loader import PORTRAITS, AssetLoader
from ui.inventory_overlay import InventoryOverlay
from ui.theme import (
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_HUD_BUTTON,
    COLOR_HUD_BUTTON_HOVER,
    COLOR_SHADOW,
    COLOR_TEXT,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_MUTED,
    COLOR_TRUCO_BANNER_BG,
    COLOR_TRUCO_BG,
    COLOR_TRUCO_DRAW,
    COLOR_TRUCO_EMPTY_SLOT,
    COLOR_TRUCO_FELT,
    COLOR_TRUCO_FELT_LINE,
    COLOR_TRUCO_TEAM_A,
    COLOR_TRUCO_TEAM_B,
    COLOR_TRUCO_WOOD,
    ColorRGB,
)

DEFAULT_TABLE_ID = 'mesa_1'
BOSS_TABLE_ID = 'boss_ovudo'
TRICK_RESULT_SECONDS = 1.0
EFFECT_BANNER_SECONDS = 2.5

HUD_HEIGHT = 56
INVENTORY_BUTTON_RECT = pygame.Rect(975, 10, 155, 36)
HAND_CARD_SIZE = (96, 136)
BOT_CARD_SIZE = (64, 90)
PLAYED_CARD_SIZE = (72, 102)
PORTRAIT_SIZE = (56, 56)

TABLE_RECT = pygame.Rect(230, 96, 820, 440)

# centro da mão de cada assento
HAND_CENTERS: dict[SeatPosition, tuple[int, int]] = {
    SeatPosition.BOTTOM: (640, 622),
    SeatPosition.TOP: (640, 140),
    SeatPosition.LEFT: (120, 420),
    SeatPosition.RIGHT: (1160, 420),
}
# centro do retrato de cada assento (o nome fica logo abaixo)
PORTRAIT_CENTERS: dict[SeatPosition, tuple[int, int]] = {
    SeatPosition.BOTTOM: (450, 600),
    SeatPosition.TOP: (470, 128),
    SeatPosition.LEFT: (120, 280),
    SeatPosition.RIGHT: (1160, 280),
}
# centro da carta jogada por cada assento na vaza
PLAYED_CENTERS: dict[SeatPosition, tuple[int, int]] = {
    SeatPosition.BOTTOM: (640, 462),
    SeatPosition.TOP: (640, 268),
    SeatPosition.LEFT: (470, 365),
    SeatPosition.RIGHT: (810, 365),
}
VIRA_CENTER = (330, 365)
BANNER_RECT = pygame.Rect(0, 0, 260, 56)
BANNER_SEPARATOR = ' · '
BANNER_RECT.center = (640, 365)

# retrato de cada jogador, quando o `player_id` não é o nome do arquivo
PORTRAIT_BY_PLAYER: dict[str, str] = {'ovudo_dumpty': 'ovudo'}

TEAM_NAMES: dict[TeamId, str] = {TeamId.TEAM_A: 'Dupla A', TeamId.TEAM_B: 'Dupla B'}
TRICK_LABELS: dict[TrickOutcome, tuple[str, ColorRGB]] = {
    TrickOutcome.TEAM_A: ('A', COLOR_TRUCO_TEAM_A),
    TrickOutcome.TEAM_B: ('B', COLOR_TRUCO_TEAM_B),
    TrickOutcome.DRAW: ('E', COLOR_TRUCO_DRAW),
}


@dataclass(frozen=True, slots=True)
class TrickResult:
    """Vaza que acabou de terminar, mantida na mesa por alguns instantes.

    Attributes:
        cards: As quatro cartas da vaza, com quem jogou cada uma.
        message: Texto do aviso (quem levou a vaza e, se for o caso, a mão).
    """

    cards: tuple[PlayedCard, ...]
    message: str


def detect_trick_result(previous: MatchState, current: MatchState) -> TrickResult | None:
    """Reconstrói a vaza encerrada entre dois estados consecutivos do motor.

    O motor resolve a vaza assim que a 4ª carta é jogada e limpa `table_cards`.
    Por isso, as quatro cartas são as três que já estavam na mesa mais a carta que
    saiu da mão do último jogador.

    Args:
        previous: Estado observado no quadro anterior.
        current: Estado atual do motor.

    Returns:
        A vaza encerrada com a mensagem do aviso, ou `None` se nenhuma vaza terminou.
    """
    before, after = previous.round_state, current.round_state
    same_hand = before.hand_number == after.hand_number
    if not same_hand or len(after.trick_winners) <= len(before.trick_winners):
        hand_message = _hand_result_message(previous, current)
        if hand_message is None:
            return None
        return TrickResult(cards=(), message=hand_message)

    # as cartas que saíram das mãos, na ordem dos turnos a partir de quem era a vez
    players = previous.players
    first = next(
        index
        for index, player in enumerate(players)
        if player.player_id == previous.current_turn_player_id
    )
    # cartas já na mesa da vaza seguinte não fazem parte da vaza encerrada
    next_trick_cards = set(after.table_cards)
    cards = before.table_cards
    for offset in range(len(players)):
        old = players[(first + offset) % len(players)]
        new = current.get_player(old.player_id)
        cards += tuple(
            PlayedCard(player_id=old.player_id, card=card)
            for card in old.hand
            if card not in new.hand
            and PlayedCard(player_id=old.player_id, card=card) not in next_trick_cards
        )

    outcome = after.trick_winners[-1]
    message = 'Empate na vaza' if outcome is TrickOutcome.DRAW else _trick_winner(outcome)
    hand_message = _hand_result_message(previous, current)
    if hand_message is not None:
        message = f'{message}{BANNER_SEPARATOR}{hand_message}'
    return TrickResult(cards=cards, message=message)


def _trick_winner(outcome: TrickOutcome) -> str:
    team = TeamId.TEAM_A if outcome is TrickOutcome.TEAM_A else TeamId.TEAM_B
    return f'{TEAM_NAMES[team]} levou a vaza'


def _hand_result_message(previous: MatchState, current: MatchState) -> str | None:
    """Texto do fim de mão, quando o estado acabou de entrar em fim de mão/partida."""
    finished = (MatchPhase.HAND_FINISHED, MatchPhase.MATCH_FINISHED)
    if current.phase not in finished or previous.phase in finished:
        return None
    gain_a = current.scores.team_a - previous.scores.team_a
    gain_b = current.scores.team_b - previous.scores.team_b
    if gain_a > 0:
        return f'{TEAM_NAMES[TeamId.TEAM_A]} +{gain_a}'
    if gain_b > 0:
        return f'{TEAM_NAMES[TeamId.TEAM_B]} +{gain_b}'
    return 'Mão empatada'


class TrucoScene(Scene):
    """Mesa 2v2: Gartô embaixo, parceiro em cima e rivais nas laterais."""

    def __init__(self, manager: SceneManager) -> None:
        """Prepara fontes, overlay de inventário e assets; a partida inicia em `on_enter`.

        Args:
            manager: Gerenciador responsável pelas transições.
        """
        super().__init__(manager)
        if not pygame.font.get_init():
            pygame.font.init()
        self.assets = AssetLoader()
        self.table_id: str = DEFAULT_TABLE_ID
        self.engine = PaulistaTrucoEngine(players=build_table_players(DEFAULT_TABLE_ID))
        self.table_title = get_table_config(DEFAULT_TABLE_ID).title
        self.inventory_overlay = InventoryOverlay(self.game_state, assets=self.assets)
        self.inventory_button_rect: pygame.Rect = INVENTORY_BUTTON_RECT.copy()
        self.last_effect_result: EffectResult | None = None
        self._effect_banner: str | None = None
        self._effect_banner_timer: float = 0.0
        self.trick_result: TrickResult | None = None
        self._trick_timer = 0.0
        self._last_state: MatchState = self.engine.get_state()
        self._portraits: dict[str, pygame.Surface] = {}
        self._font_title = pygame.font.SysFont('arial', 20, bold=True)
        self._font_score = pygame.font.SysFont('arial', 24, bold=True)
        self._font_name = pygame.font.SysFont('arial', 17, bold=True)
        self._font_small = pygame.font.SysFont('arial', 15, bold=True)
        self._font_banner = pygame.font.SysFont('arial', 20, bold=True)
        self._font_initials = pygame.font.SysFont('arial', 24, bold=True)

    @property
    def showing_trick_result(self) -> bool:
        """Indica se o aviso de fim de vaza/mão ainda está na tela."""
        return self.trick_result is not None

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Inicia a partida da mesa indicada em `context['table_id']`.

        Args:
            context: Pode conter `table_id` (`mesa_1`, `mesa_2`, `mesa_3` ou `boss_ovudo`).
        """
        context = context or {}
        table_id = context.get('table_id', DEFAULT_TABLE_ID)
        if not isinstance(table_id, str) or table_id not in TABLE_CONFIGS:
            table_id = DEFAULT_TABLE_ID
        self.table_id = table_id
        self.table_title = get_table_config(table_id).title
        self.engine = PaulistaTrucoEngine(players=build_table_players(table_id))
        self.inventory_overlay.close()
        self.last_effect_result = None
        self._effect_banner = None
        self._effect_banner_timer = 0.0
        # as mesas repetem ids (rival_1, rival_2): retratos da mesa anterior não valem aqui
        self._portraits.clear()
        self.trick_result = None
        self._trick_timer = 0.0
        self._last_state = self.engine.get_state()

    def on_exit(self) -> None:
        """Fecha o overlay de inventário e limpa avisos transitórios ao sair da mesa."""
        self.inventory_overlay.close()
        self._effect_banner = None
        self._effect_banner_timer = 0.0

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa overlay de inventário (I/ESC/botão) e retorno com `Esc`.

        Args:
            events: Eventos do quadro atual.
        """
        allow_items = self.table_id == BOSS_TABLE_ID
        for event in events:
            if self.inventory_overlay.handle_event(
                event,
                engine=self.engine,
                allow_items=allow_items,
            ):
                effect_result = self.inventory_overlay.pop_effect_result()
                if effect_result is not None and effect_result.success:
                    self._on_item_activated(effect_result)
                continue

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.inventory_button_rect.collidepoint(event.pos):
                    self.inventory_overlay.open()
                    continue

            is_escape = event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            if is_escape and self.manager.previous_state is not None:
                # a cutscene não pode ser reaberta sem `dialogue_id`: volta direto ao mapa
                if self.manager.previous_state is SceneState.CUTSCENE:
                    self.manager.change_scene(SceneState.BAR_MAP)
                else:
                    self.manager.go_back()
                return

    def _on_item_activated(self, result: EffectResult) -> None:
        """Registra o resultado, exibe o banner do superpoder e dispara SFX."""
        self.last_effect_result = result
        self._effect_banner = result.message
        self._effect_banner_timer = EFFECT_BANNER_SECONDS
        self.inventory_overlay.close()
        audio = getattr(self.manager, 'audio', None)
        if audio is not None and hasattr(audio, 'play_sfx'):
            audio.play_sfx('powerup')

    def update(self, dt: float) -> None:
        """Detecta o fim de vaza/mão e controla temporizadores quando o modal está fechado.

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """
        if self.inventory_overlay.is_open:
            return

        if self._effect_banner is not None:
            self._effect_banner_timer -= dt
            if self._effect_banner_timer <= 0:
                self._effect_banner = None
                self._effect_banner_timer = 0.0

        state = self.engine.get_state()
        if state is not self._last_state:
            result = detect_trick_result(self._last_state, state)
            if result is not None:
                self.trick_result = result
                self._trick_timer = TRICK_RESULT_SECONDS
            self._last_state = state

        if self.trick_result is not None:
            self._trick_timer -= dt
            if self._trick_timer <= 0:
                self.trick_result = None

    # --- desenho -------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha mesa, mãos, vaza, vira/manilha, placar, avisos e overlay.

        Args:
            surface: Superfície principal (1280x720).
        """
        state = self.engine.get_state()
        surface.fill(COLOR_TRUCO_BG)
        pygame.draw.rect(surface, COLOR_TRUCO_WOOD, TABLE_RECT, border_radius=140)
        felt = TABLE_RECT.inflate(-24, -24)
        pygame.draw.rect(surface, COLOR_TRUCO_FELT, felt, border_radius=128)
        pygame.draw.rect(surface, COLOR_TRUCO_FELT_LINE, felt.inflate(-24, -24), 2, 116)

        self._draw_hud(surface, state)
        self._draw_vira(surface, state)
        for player in state.players:
            self._draw_player(surface, state, player)
        self._draw_table_cards(surface, state)
        self._draw_status(surface, state)
        if self.trick_result is not None:
            self._draw_banner(surface, self.trick_result.message)
        elif self._effect_banner is not None:
            self._draw_banner(surface, self._effect_banner)

        self.inventory_overlay.draw(surface)

    def _draw_hud(self, surface: pygame.Surface, state: MatchState) -> None:
        """Faixa superior: mesa, placar, histórico das 3 vazas, inventário e aposta."""
        hud = pygame.Rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT)
        pygame.draw.rect(surface, COLOR_HUD_BG, hud)
        pygame.draw.line(surface, COLOR_HUD_BORDER, hud.bottomleft, hud.bottomright, 2)
        self._text(surface, self.table_title, self._font_title, COLOR_TEXT_MUTED, midleft=(20, 28))

        scores = state.scores
        score = f'Dupla A  {scores.team_a}  x  {scores.team_b}  Dupla B'
        self._text(surface, score, self._font_score, COLOR_TEXT, center=(640, 28))

        winners = state.round_state.trick_winners
        self._text(surface, 'Vazas', self._font_small, COLOR_TEXT_MUTED, midright=(860, 28))
        for index in range(3):
            center = (882 + index * 30, 28)
            if index < len(winners):
                label, color = TRICK_LABELS[winners[index]]
                pygame.draw.circle(surface, color, center, 13)
                self._text(surface, label, self._font_small, COLOR_SHADOW, center=center)
            else:
                pygame.draw.circle(surface, COLOR_TRUCO_EMPTY_SLOT, center, 13, 2)

        is_btn_hovered = self.inventory_button_rect.collidepoint(pygame.mouse.get_pos())
        btn_color = COLOR_HUD_BUTTON_HOVER if is_btn_hovered else COLOR_HUD_BUTTON
        pygame.draw.rect(surface, btn_color, self.inventory_button_rect, border_radius=6)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, self.inventory_button_rect, 2, border_radius=6)
        self._text(
            surface,
            '[I] Inventário',
            self._font_small,
            COLOR_TEXT,
            center=self.inventory_button_rect.center,
        )

        bet = state.round_state.bet
        if bet.awaiting_response and bet.pending_value is not None:
            label, color = f'Pedido: {bet.pending_value}', COLOR_TEXT_HIGHLIGHT
        else:
            label, color = f'Vale {bet.current_value}', COLOR_TEXT
        self._text(surface, label, self._font_score, color, midright=(SCREEN_WIDTH - 20, 28))

    def _draw_vira(self, surface: pygame.Surface, state: MatchState) -> None:
        """Vira no canto esquerdo da mesa com a manilha da rodada escrita abaixo."""
        hand = state.round_state
        if hand.vira is None or hand.manilha_rank is None:
            return
        rect = pygame.Rect((0, 0), PLAYED_CARD_SIZE)
        rect.center = VIRA_CENTER
        surface.blit(self.assets.card(hand.vira, size=PLAYED_CARD_SIZE), rect)
        self._text(
            surface, 'VIRA', self._font_small, COLOR_TEXT, midbottom=(rect.centerx, rect.top - 6)
        )
        manilha = f'Manilha: {hand.manilha_rank.value}'
        self._text(
            surface,
            manilha,
            self._font_name,
            COLOR_TEXT_HIGHLIGHT,
            midtop=(rect.centerx, rect.bottom + 6),
        )

    def _draw_player(self, surface: pygame.Surface, state: MatchState, player: PlayerState) -> None:
        """Retrato, nome (dourado na vez do jogador) e cartas na mão do assento."""
        is_turn = (
            state.phase is MatchPhase.PLAYING and state.current_turn_player_id == player.player_id
        )
        portrait_rect = pygame.Rect((0, 0), PORTRAIT_SIZE)
        portrait_rect.center = PORTRAIT_CENTERS[player.seat]
        surface.blit(self._portrait(player), portrait_rect)
        border = COLOR_TEXT_HIGHLIGHT if is_turn else COLOR_HUD_BORDER
        pygame.draw.rect(surface, border, portrait_rect.inflate(4, 4), 3 if is_turn else 1, 6)
        name_color = COLOR_TEXT_HIGHLIGHT if is_turn else COLOR_TEXT
        name_pos = (portrait_rect.centerx, portrait_rect.bottom + 6)
        self._text(surface, player.name, self._font_name, name_color, midtop=name_pos)

        face_up = [self._is_face_up(state, player, card) for card in player.hand]
        size = HAND_CARD_SIZE if player.is_human else BOT_CARD_SIZE
        any_open = any(face_up)
        step = size[0] + 8 if player.is_human or any_open else size[0] // 2
        cx, cy = HAND_CENTERS[player.seat]
        count = len(player.hand)
        for index, (card, is_open) in enumerate(zip(player.hand, face_up, strict=True)):
            rect = pygame.Rect((0, 0), size)
            rect.center = (cx + round((index - (count - 1) / 2) * step), cy)
            if is_open:
                manilha = card.rank == state.round_state.manilha_rank
                surface.blit(self.assets.card(card, manilha=manilha, size=size), rect)
            else:
                surface.blit(self.assets.card_back(size=size), rect)

    def _is_face_up(self, state: MatchState, player: PlayerState, card: Card) -> bool:
        """Decide se a carta aparece aberta para quem está jogando (o Gartô)."""
        hand = state.round_state
        if player.is_human:
            return not hand.is_iron_hand
        partner_open = (
            state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN
            and state.scores.team_a == WINNING_SCORE - 1
            and player.team is TeamId.TEAM_A
        )
        if partner_open:
            return True
        return any(
            item.player_id == player.player_id and item.card == card for item in hand.revealed_cards
        )

    def _draw_table_cards(self, surface: pygame.Surface, state: MatchState) -> None:
        """Cartas da vaza em frente a quem jogou; no fim da vaza, as 4 ficam visíveis."""
        cards = state.round_state.table_cards
        if self.trick_result is not None and self.trick_result.cards:
            cards = self.trick_result.cards
        manilha_rank = state.round_state.manilha_rank
        for play in cards:
            seat = state.get_player(play.player_id).seat
            rect = pygame.Rect((0, 0), PLAYED_CARD_SIZE)
            rect.center = PLAYED_CENTERS[seat]
            manilha = play.card.rank == manilha_rank
            surface.blit(self.assets.card(play.card, manilha=manilha, size=PLAYED_CARD_SIZE), rect)

    def _draw_status(self, surface: pygame.Surface, state: MatchState) -> None:
        """Linha inferior com a fase da partida (turno, mão de 11, mão de ferro...)."""
        hand = state.round_state
        if state.phase is MatchPhase.MATCH_FINISHED and state.winner_team is not None:
            text = f'Fim de jogo: {TEAM_NAMES[state.winner_team]} venceu'
        elif state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
            team = TeamId.TEAM_A if state.scores.team_a == WINNING_SCORE - 1 else TeamId.TEAM_B
            text = f'Mão de 11: {TEAM_NAMES[team]} decide se joga ou corre'
        elif state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE:
            text = f'Aguardando resposta ao pedido de {hand.bet.pending_value}'
        elif state.phase is MatchPhase.HAND_FINISHED:
            text = 'Fim da mão'
        elif state.phase is MatchPhase.PLAYING:
            text = f'Vez de {state.current_player.name}'
        else:
            text = ''
        if hand.is_iron_hand:
            text = f'Mão de Ferro (11 x 11): cartas no escuro · {text}'
        self._text(surface, text, self._font_name, COLOR_TEXT_HIGHLIGHT, center=(640, 706))

    def _draw_banner(self, surface: pygame.Surface, message: str) -> None:
        """Aviso curto no centro da mesa com quem levou a vaza/mão ou poder ativado.

        Fim de vaza e fim de mão juntos (`'... · ...'`) vão em duas linhas, para o aviso
        caber entre as cartas jogadas pelos rivais nas laterais.
        """
        lines = message.split(BANNER_SEPARATOR)
        line_height = self._font_banner.get_linesize()
        text_width = max(self._font_banner.size(line)[0] for line in lines)
        width = max(BANNER_RECT.width, text_width + 32)
        height = max(BANNER_RECT.height, line_height * len(lines) + 20)
        rect = pygame.Rect(0, 0, width, height)
        rect.center = BANNER_RECT.center
        banner = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(banner, COLOR_TRUCO_BANNER_BG, banner.get_rect(), border_radius=10)
        surface.blit(banner, rect)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, rect, 2, border_radius=10)
        first_y = rect.centery - line_height * (len(lines) - 1) / 2
        for index, line in enumerate(lines):
            center = (rect.centerx, round(first_y + index * line_height))
            self._text(surface, line, self._font_banner, COLOR_TEXT_HIGHLIGHT, center=center)

    # --- auxiliares ----------------------------------------------------------------

    def _portrait(self, player: PlayerState) -> pygame.Surface:
        """Retrato do `AssetLoader` ou, sem arte, um avatar com as iniciais."""
        if player.player_id not in self._portraits:
            name = PORTRAIT_BY_PLAYER.get(player.player_id, player.player_id)
            if self.assets.has_image(PORTRAITS, name):
                image = self.assets.portrait(name, size=PORTRAIT_SIZE)
            else:
                image = pygame.Surface(PORTRAIT_SIZE)
                image.fill(speaker_color(player.name))
                initials = self._font_initials.render(
                    speaker_initials(player.name), True, COLOR_TEXT
                )
                image.blit(initials, initials.get_rect(center=image.get_rect().center))
            self._portraits[player.player_id] = image
        return self._portraits[player.player_id]

    def _text(
        self,
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: ColorRGB,
        **anchor: tuple[int, int],
    ) -> None:
        """Escreve `text` com sombra, posicionado pela âncora (`center=`, `midleft=`...)."""
        if not text:
            return
        label = font.render(text, True, color)
        shadow = font.render(text, True, COLOR_SHADOW)
        rect = label.get_rect(**anchor)
        surface.blit(shadow, rect.move(1, 2))
        surface.blit(label, rect)
