"""Cena da mesa de Truco Paulista 2v2 (`SceneState.TRUCO`): layout e jogabilidade.

Mostra e orquestra o `MatchState` de um `TrucoEngine` (`PaulistaTrucoEngine`) em tempo
real: mãos dos quatro assentos, vira e manilha, cartas da vaza, placar, histórico das
vazas, apostas (`3/6/9/12`), Mão de 11, Mão de Ferro, turnos automáticos dos bots,
controles por mouse/teclado e overlay modal de inventário (`InventoryOverlay`) preservando a mesa.

Exemplo de uso a partir do mapa ou de um diálogo:

.. code-block:: python

    self.manager.change_scene(SceneState.TRUCO, {'table_id': 'mesa_1'})
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import pygame

from core.inventory import EffectResult
from core.settings import SCREEN_WIDTH
from core.truco.bot_policy import TrucoBotPolicy
from core.truco.bots import BotDecision, BotPolicy, BotState
from core.truco.cards import Card
from core.truco.engine import TrucoEngine
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import (
    BET_LADDER,
    WINNING_SCORE,
    MatchPhase,
    MatchState,
    PlayedCard,
    PlayerState,
    SeatPosition,
    TeamId,
    TrickOutcome,
    TrucoResponse,
)
from data.items import ITEMS, EffectType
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
from ui.truco_signals import TrucoSignals

DEFAULT_TABLE_ID = 'mesa_1'
BOSS_TABLE_ID = 'boss_ovudo'
TRICK_RESULT_SECONDS = 1.0
EFFECT_BANNER_SECONDS = 2.5
BOT_ACTION_DELAY = 0.75
CARD_HOVER_LIFT = 12

HUD_HEIGHT = 56
HAND_CARD_SIZE = (96, 136)
BOT_CARD_SIZE = (64, 90)
PLAYED_CARD_SIZE = (72, 102)
PORTRAIT_SIZE = (56, 56)

CONTROL_X = 956
CONTROL_Y = 542
CONTROL_WIDTH = 300
CONTROL_HEIGHT = 34
CONTROL_STEP = 40

BET_LABELS: dict[int, str] = {3: 'Truco!', 6: 'Seis!', 9: 'Nove!', 12: 'Doze!'}
CONFIRM_KEYS: tuple[int, ...] = (pygame.K_RETURN, pygame.K_KP_ENTER)
CARD_HOTKEYS: tuple[tuple[int, int], ...] = (
    (pygame.K_1, pygame.K_KP1),
    (pygame.K_2, pygame.K_KP2),
    (pygame.K_3, pygame.K_KP3),
)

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

EFFECT_ITEM_NAMES: dict[EffectType, str] = {item.effect_type: item.name for item in ITEMS}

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


@dataclass(frozen=True, slots=True)
class Control:
    """Botão clicável e atalhos de teclado disponíveis no contexto atual."""

    label: str
    keys: tuple[int, ...]
    action: Callable[[], object]
    enabled: bool = True


def _resolve_table_id(raw_table_id: object, fallback: str = DEFAULT_TABLE_ID) -> str:
    """Retorna um `table_id` válido do catálogo ou aplica fallback seguro."""
    if isinstance(raw_table_id, str) and raw_table_id in TABLE_CONFIGS:
        return raw_table_id
    return fallback


class _RecordingPolicy:
    """Repassa as decisões à política padrão e guarda quem decidiu o quê.

    `step_bot_turn` devolve só o estado; a cena precisa da `BotDecision` para os
    balões de aposta ("Truco!", "Corro!") que não vêm como fala do bot.
    """

    def __init__(self, inner: BotPolicy) -> None:
        self._inner = inner
        self._decisions: list[tuple[str, BotDecision]] = []

    def decide(self, match_state: MatchState, bot_state: BotState) -> BotDecision:
        decision = self._inner.decide(match_state, bot_state)
        self._decisions.append((bot_state.player_id, decision))
        return decision

    def pop_decisions(self) -> list[tuple[str, BotDecision]]:
        decisions, self._decisions = self._decisions, []
        return decisions


class TrucoScene(Scene):
    """Mesa 2v2: Gartô embaixo, parceiro em cima e rivais nas laterais."""

    def __init__(self, manager: SceneManager) -> None:
        """Prepara fontes, assets e estado inicial; o motor é gerido em `on_enter`.

        Args:
            manager: Gerenciador responsável pelas transições.
        """
        super().__init__(manager)
        if not pygame.font.get_init():
            pygame.font.init()
        self.assets = AssetLoader()
        self.inventory_overlay = InventoryOverlay(self.game_state, assets=self.assets)
        self.signals = TrucoSignals()
        self.engine: TrucoEngine = PaulistaTrucoEngine(
            players=build_table_players(DEFAULT_TABLE_ID)
        )
        self._bot_policy = self._wrap_engine_policy()
        self._table_id: str = DEFAULT_TABLE_ID
        self.table_title = get_table_config(DEFAULT_TABLE_ID).title
        self.last_effect_result: EffectResult | None = None
        self._effect_banner: str | None = None
        self._effect_banner_timer = 0.0
        self.trick_result: TrickResult | None = None
        self._trick_timer = 0.0
        self._bot_timer = 0.0
        self._auto_signature: tuple[MatchPhase, str, int, int, int | None] | None = None
        self._mouse_pos: tuple[int, int] = (-1, -1)
        self._selected_card = 0
        self._last_state: MatchState = self.engine.get_state()
        self._portraits: dict[str, pygame.Surface] = {}
        self._font_title = pygame.font.SysFont('arial', 20, bold=True)
        self._font_score = pygame.font.SysFont('arial', 24, bold=True)
        self._font_name = pygame.font.SysFont('arial', 17, bold=True)
        self._font_small = pygame.font.SysFont('arial', 15, bold=True)
        self._font_banner = pygame.font.SysFont('arial', 20, bold=True)
        self._font_initials = pygame.font.SysFont('arial', 24, bold=True)

    @property
    def table_id(self) -> str:
        """Retorna o identificador da mesa atualmente configurada."""
        return self._table_id

    @property
    def showing_trick_result(self) -> bool:
        """Indica se o aviso de fim de vaza/mão ainda está na tela."""
        return self.trick_result is not None

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Inicia ou preserva a partida conforme o contexto recebido na transição.

        Args:
            context: Pode conter `table_id` e/ou `engine` (`TrucoEngine`). Quando
                omitido ou vazio durante partida ativa (ex.: volta do inventário),
                preserva o motor e o placar em andamento.

        Raises:
            TypeError: Se `context['engine']` não implementar `TrucoEngine`.
        """
        context = context or {}
        self.inventory_overlay.close()
        raw_engine = context.get('engine')
        has_table_id = 'table_id' in context

        if raw_engine is not None:
            if not isinstance(raw_engine, TrucoEngine):
                raise TypeError('A mesa precisa de um TrucoEngine.')
            if has_table_id:
                self._table_id = _resolve_table_id(context.get('table_id'))
                self.table_title = get_table_config(self._table_id).title
            if raw_engine is not self.engine:
                self.engine = raw_engine
                self._reset_match_view()
            else:
                self._bot_timer = 0.0
                self._auto_signature = None
                self._last_state = self.engine.get_state()
            return

        if has_table_id or self.engine.get_state().is_finished:
            table_id = (
                _resolve_table_id(context.get('table_id')) if has_table_id else self._table_id
            )
            self._table_id = table_id
            self.table_title = get_table_config(table_id).title
            self.engine = PaulistaTrucoEngine(players=build_table_players(table_id))
            self._reset_match_view()
            return

        # Retorno de outra cena (ex.: inventário) mantém a partida ativa em memória
        self._bot_timer = 0.0
        self._auto_signature = None
        self._last_state = self.engine.get_state()

    def on_exit(self) -> None:
        """Fecha o overlay de inventário e limpa avisos transitórios ao sair da mesa."""
        self.inventory_overlay.close()
        self._effect_banner = None
        self._effect_banner_timer = 0.0

    def _wrap_engine_policy(self) -> _RecordingPolicy:
        """Envolve a política do motor atual para registrar decisões sem sobrescrevê-la."""
        engine_policy = getattr(self.engine, '_bot_policy', None)
        inner = engine_policy if isinstance(engine_policy, BotPolicy) else TrucoBotPolicy()
        return _RecordingPolicy(inner)

    def _reset_match_view(self) -> None:
        """Limpa caches visuais e temporizadores ao iniciar ou trocar de motor."""
        # as mesas repetem ids (rival_1, rival_2): retratos da mesa anterior não valem aqui
        self._portraits.clear()
        self.signals.reset()
        self._bot_policy = self._wrap_engine_policy()
        self.last_effect_result = None
        self._effect_banner = None
        self._effect_banner_timer = 0.0
        self.trick_result = None
        self._trick_timer = 0.0
        self._bot_timer = 0.0
        self._auto_signature = None
        self._selected_card = 0
        self._last_state = self.engine.get_state()

    def _sync_trick_result(self) -> None:
        """Detecta transição de vaza/mão desde o último estado observado."""
        state = self.engine.get_state()
        if state is not self._last_state:
            result = detect_trick_result(self._last_state, state)
            if result is not None:
                self.trick_result = result
                self._trick_timer = TRICK_RESULT_SECONDS
            self._last_state = state

    def _can_human_play(self, state: MatchState) -> bool:
        """Indica se o humano pode selecionar ou jogar uma carta agora."""
        human = state.human_player
        return (
            not self.showing_trick_result
            and state.phase is MatchPhase.PLAYING
            and human is not None
            and state.current_player == human
            and len(human.hand) > 0
        )

    def _human_card_rects(self, count: int) -> list[pygame.Rect]:
        """Calcula os retângulos-base das cartas da mão do Gartô."""
        step = HAND_CARD_SIZE[0] + 8
        cx, cy = HAND_CENTERS[SeatPosition.BOTTOM]
        rects: list[pygame.Rect] = []
        for index in range(count):
            rect = pygame.Rect((0, 0), HAND_CARD_SIZE)
            rect.center = (cx + round((index - (count - 1) / 2) * step), cy)
            rects.append(rect)
        return rects

    def _control_rect(self, index: int) -> pygame.Rect:
        """Retorna a área clicável do botão contextual de índice informado."""
        return pygame.Rect(
            CONTROL_X,
            CONTROL_Y + CONTROL_STEP * index,
            CONTROL_WIDTH,
            CONTROL_HEIGHT,
        )

    def _build_controls(self, state: MatchState) -> list[Control]:
        """Monta os botões e atalhos válidos para a fase e o turno atuais."""
        controls: list[Control] = [
            Control('[I] Inventário', (pygame.K_i,), self._open_inventory, enabled=True),
        ]
        human = state.human_player
        if human is None:
            return controls

        phase, hand = state.phase, state.round_state
        if phase is MatchPhase.MATCH_FINISHED:
            controls.append(
                Control(
                    '[Enter] Continuar',
                    CONFIRM_KEYS,
                    self._return_to_bar,
                    enabled=not self.showing_trick_result,
                )
            )
        elif phase is MatchPhase.HAND_FINISHED and not self.showing_trick_result:
            controls.append(
                Control(
                    '[Enter] Próxima mão',
                    CONFIRM_KEYS,
                    self._start_next_hand,
                    enabled=True,
                )
            )
        elif phase is MatchPhase.PLAYING:
            bet = hand.bet
            if bet.current_value < BET_LADDER[-1]:
                next_value = BET_LADDER[BET_LADDER.index(bet.current_value) + 1]
                can_raise = (
                    state.current_player == human
                    and not self.showing_trick_result
                    and not (hand.is_hand_of_eleven or hand.is_iron_hand)
                    and bet.requester_team is not human.team
                )
                controls.append(
                    Control(
                        f'[T] {BET_LABELS[next_value]}',
                        (pygame.K_t,),
                        partial(self._request_truco, human.player_id),
                        enabled=can_raise,
                    )
                )
            else:
                controls.append(
                    Control(
                        '[T] Aposta máxima (12)',
                        (pygame.K_t,),
                        partial(self._request_truco, human.player_id),
                        enabled=False,
                    )
                )
        elif (
            phase is MatchPhase.AWAITING_TRUCO_RESPONSE
            and hand.bet.requester_team is not human.team
        ):
            active = not self.showing_trick_result
            pending = hand.bet.pending_value
            can_subir = active and pending is not None and pending < BET_LADDER[-1]
            if pending is not None and pending < BET_LADDER[-1]:
                subir_label = f'[S] Subir ({BET_LADDER[BET_LADDER.index(pending) + 1]})'
            else:
                subir_label = '[S] Subir (máx)'
            controls.extend(
                (
                    Control(
                        '[A] Aceitar',
                        (pygame.K_a,),
                        partial(self._respond_truco, human.player_id, TrucoResponse.ACCEPT),
                        enabled=active,
                    ),
                    Control(
                        subir_label,
                        (pygame.K_s,),
                        partial(self._respond_truco, human.player_id, TrucoResponse.RAISE),
                        enabled=can_subir,
                    ),
                    Control(
                        '[C] Correr',
                        (pygame.K_c,),
                        partial(self._respond_truco, human.player_id, TrucoResponse.FOLD),
                        enabled=active,
                    ),
                )
            )
        elif (
            phase is MatchPhase.AWAITING_HAND_OF_ELEVEN
            and state.scores.for_team(human.team) == WINNING_SCORE - 1
        ):
            active = not self.showing_trick_result
            controls.extend(
                (
                    Control(
                        '[A / Enter] Jogar (3 pts)',
                        (pygame.K_a, *CONFIRM_KEYS),
                        partial(self._respond_hand_of_eleven, human.player_id, True),
                        enabled=active,
                    ),
                    Control(
                        '[C] Correr (ceder 1)',
                        (pygame.K_c,),
                        partial(self._respond_hand_of_eleven, human.player_id, False),
                        enabled=active,
                    ),
                )
            )
        return controls

    def _open_inventory(self) -> None:
        """Abre o overlay modal de inventário preservando a partida atual em memória."""
        self.inventory_overlay.open()

    def _defeat_dialogue_id(self) -> str:
        """Retorna o identificador do roteiro de derrota correspondente à mesa atual."""
        if self._table_id == BOSS_TABLE_ID:
            return 'desafio_final_derrota'
        return f'{self._table_id}_derrota'

    def _return_to_bar(self) -> None:
        """Encaminha o fim da partida.

        - Vitória nas mesas 1-3: segue para a cutscene `mesa_X_vitoria` e volta ao bar,
          que registra a moeda e o item.
        - Vitória no Boss: registra e segue para a cutscene `desafio_final_vitoria` e `VICTORY`.
        - Derrota em qualquer mesa (inclusive o Boss): cutscene de derrota e `DEFEAT`.
        """
        state = self.engine.get_state()
        won = state.winner_team is TeamId.TEAM_A
        if won and self._table_id == BOSS_TABLE_ID:
            self.game_state.record_boss_victory()
            self.manager.change_scene(
                SceneState.CUTSCENE,
                {
                    'dialogue_id': 'desafio_final_vitoria',
                    'next_state': SceneState.VICTORY,
                },
            )
            return

        if won:
            self.manager.change_scene(
                SceneState.CUTSCENE,
                {
                    'dialogue_id': f'{self._table_id}_vitoria',
                    'next_state': SceneState.BAR_MAP,
                    'next_context': {
                        'table_id': self._table_id,
                        'won': True,
                    },
                },
            )
            return

        self.game_state.record_defeat()
        self.manager.change_scene(
            SceneState.CUTSCENE,
            {
                'dialogue_id': self._defeat_dialogue_id(),
                'next_state': SceneState.DEFEAT,
                'next_context': {
                    'table_id': self._table_id,
                    'won': False,
                },
            },
        )

    def _start_next_hand(self) -> None:
        """Inicia a próxima mão no motor e sincroniza a visualização."""
        self.engine.start_hand()
        self._selected_card = 0
        self._bot_timer = 0.0
        self._sync_trick_result()

    def _play_human_card(self, human: PlayerState, card_index: int) -> None:
        """Executa a jogada de uma carta do Gartô no motor."""
        self.engine.play_card(human.player_id, card_index)
        self._play_sfx('card')
        self._selected_card = 0
        self._sync_trick_result()

    def _request_truco(self, player_id: str) -> None:
        """Solicita aumento de aposta em nome do jogador humano."""
        self.engine.request_truco(player_id)
        self._play_sfx('truco')
        self._sync_trick_result()

    def _respond_truco(self, player_id: str, response: TrucoResponse) -> None:
        """Responde a um pedido de aumento da dupla adversária."""
        self.engine.respond_truco(player_id, response)
        if response is TrucoResponse.RAISE:
            self._play_sfx('truco')
        self._sync_trick_result()

    def _respond_hand_of_eleven(self, player_id: str, accept: bool) -> None:
        """Processa a decisão do humano na Mão de 11."""
        self.engine.respond_hand_of_eleven(player_id, accept)
        self._selected_card = 0
        self._sync_trick_result()

    def _needs_auto_step(self, state: MatchState) -> bool:
        """Indica se o turno/fase atual deve avançar automaticamente."""
        hand = state.round_state
        return (
            state.phase in (MatchPhase.WAITING_START, MatchPhase.HAND_FINISHED)
            or (state.phase is MatchPhase.PLAYING and not state.current_player.is_human)
            or (
                state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE
                and hand.bet.requester_team is TeamId.TEAM_A
            )
            or (
                state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN
                and state.scores.team_b == WINNING_SCORE - 1
            )
        )

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa overlay de inventário, ações contextuais e jogadas de carta.

        Args:
            events: Eventos do quadro atual.
        """
        allow_items = self._table_id == BOSS_TABLE_ID
        for event in events:
            if self.inventory_overlay.handle_event(
                event,
                engine=self.engine,
                allow_items=allow_items,
            ):
                effect_result = self.inventory_overlay.pop_effect_result()
                if effect_result is not None and effect_result.success:
                    self._on_item_activated(effect_result)
                    self._sync_trick_result()
                continue

            if self.signals.handle_event(event, self.engine):
                self._play_sfx('signal')
                continue

            if event.type == pygame.MOUSEMOTION:
                self._mouse_pos = event.pos
                state = self.engine.get_state()
                if self._can_human_play(state) and state.human_player is not None:
                    for index, rect in enumerate(
                        self._human_card_rects(len(state.human_player.hand))
                    ):
                        hit_rect = rect.union(rect.move(0, -CARD_HOVER_LIFT))
                        if hit_rect.collidepoint(event.pos):
                            self._selected_card = index
                            break
                continue

            clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            key = event.key if event.type == pygame.KEYDOWN else None
            if not clicked and key is None:
                continue

            state = self.engine.get_state()
            for index, control in enumerate(self._build_controls(state)):
                if not control.enabled:
                    continue
                if key in control.keys or (
                    clicked and self._control_rect(index).collidepoint(event.pos)
                ):
                    control.action()
                    if self.manager.current_scene is not self:
                        return
                    self._sync_trick_result()
                    break
            else:
                if self._can_human_play(state) and state.human_player is not None:
                    self._handle_card_input(event, state.human_player, key, clicked)

    def _format_effect_banner(self, result: EffectResult) -> str:
        """Formata o banner do superpoder incluindo o nome do item e o resultado."""
        item_name = result.effect_type and EFFECT_ITEM_NAMES.get(result.effect_type)
        prefix = f'{item_name}{BANNER_SEPARATOR}' if item_name is not None else ''
        if prefix and not result.message.startswith(prefix):
            return f'{prefix}{result.message}'
        return result.message

    def _on_item_activated(self, result: EffectResult) -> None:
        """Registra o resultado, exibe o banner do superpoder e dispara SFX."""
        self.last_effect_result = result
        self.trick_result = None
        self._trick_timer = 0.0
        self._effect_banner = self._format_effect_banner(result)
        self._effect_banner_timer = EFFECT_BANNER_SECONDS
        self.inventory_overlay.close()
        self._play_sfx('collect')

    def _play_sfx(self, name: str) -> None:
        """Toca um efeito sonoro se o gerenciador tiver áudio configurado."""
        audio = getattr(self.manager, 'audio', None)
        if audio is not None and hasattr(audio, 'play_sfx'):
            audio.play_sfx(name)

    def _play_bot_action_sfx(self, previous: MatchState, current: MatchState) -> None:
        """Dispara SFX de carta ou aumento de aposta após uma ação executada por bot."""
        before, after = previous.round_state, current.round_state
        if before.hand_number != after.hand_number:
            return
        if sum(len(player.hand) for player in current.players) < sum(
            len(player.hand) for player in previous.players
        ):
            self._play_sfx('card')
            return
        if (
            current.phase is MatchPhase.AWAITING_TRUCO_RESPONSE
            and after.bet.awaiting_response
            and after.bet.pending_value is not None
            and after.bet.pending_value != before.bet.pending_value
        ):
            self._play_sfx('truco')

    def _handle_card_input(
        self,
        event: pygame.event.Event,
        human: PlayerState,
        key: int | None,
        clicked: bool,
    ) -> None:
        """Processa seleção e jogada das cartas da mão do Gartô."""
        count = len(human.hand)
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            delta = -1 if key == pygame.K_LEFT else 1
            self._selected_card = (self._selected_card + delta) % count
            return
        if key in (*CONFIRM_KEYS, pygame.K_SPACE):
            self._play_human_card(human, min(self._selected_card, count - 1))
            return
        if key is not None:
            for index, hotkey_pair in enumerate(CARD_HOTKEYS):
                if key in hotkey_pair and index < count:
                    self._play_human_card(human, index)
                    return
        if clicked:
            for index, rect in enumerate(self._human_card_rects(count)):
                hit_rect = rect.union(rect.move(0, -CARD_HOVER_LIFT))
                if hit_rect.collidepoint(event.pos):
                    self._play_human_card(human, index)
                    return

    def update(self, dt: float) -> None:
        """Gerencia o banner de vaza e orquestra turnos e decisões dos bots.

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """
        if self.inventory_overlay.is_open:
            return

        self.signals.update(dt, self.engine.get_state())
        if self._effect_banner is not None:
            self._effect_banner_timer -= dt
            if self._effect_banner_timer <= 0:
                self._effect_banner = None
                self._effect_banner_timer = 0.0

        self._sync_trick_result()
        if self.trick_result is not None:
            self._trick_timer -= dt
            if self._trick_timer <= 0:
                self.trick_result = None
                self._trick_timer = 0.0
            self._bot_timer = 0.0
            self._auto_signature = None
            return

        state = self.engine.get_state()
        if not self._needs_auto_step(state):
            self._bot_timer = 0.0
            self._auto_signature = None
            return

        signature = (
            state.phase,
            state.current_turn_player_id,
            state.round_state.hand_number,
            len(state.round_state.table_cards),
            state.round_state.bet.pending_value,
        )
        if signature != self._auto_signature:
            self._auto_signature = signature
            self._bot_timer = 0.0

        self._bot_timer += dt
        if self._bot_timer < BOT_ACTION_DELAY:
            return
        self._bot_timer = 0.0

        if state.phase in (MatchPhase.WAITING_START, MatchPhase.HAND_FINISHED):
            self._start_next_hand()
        else:
            previous_state = state
            state = self.engine.step_bot_turn(self._bot_policy)
            for player_id, decision in self._bot_policy.pop_decisions():
                self.signals.on_bot_action(state, player_id, decision)
            self._play_bot_action_sfx(previous_state, state)
            self._sync_trick_result()

    # --- desenho -------------------------------------------------------------------

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha mesa, mãos, vaza, vira/manilha, placar, vazas, aposta e avisos.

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
        self._draw_controls(surface, state)
        self.signals.draw(surface, state)
        if self.trick_result is not None:
            self._draw_banner(surface, self.trick_result.message)
        elif self._effect_banner is not None:
            self._draw_banner(surface, self._effect_banner)
        self.inventory_overlay.draw(surface)

    def _draw_hud(self, surface: pygame.Surface, state: MatchState) -> None:
        """Faixa superior: mesa, placar, histórico das 3 vazas e valor da aposta."""
        hud = pygame.Rect(0, 0, SCREEN_WIDTH, HUD_HEIGHT)
        pygame.draw.rect(surface, COLOR_HUD_BG, hud)
        pygame.draw.line(surface, COLOR_HUD_BORDER, hud.bottomleft, hud.bottomright, 2)
        self._text(surface, self.table_title, self._font_title, COLOR_TEXT_MUTED, midleft=(20, 28))

        scores = state.scores
        score = f'Dupla A  {scores.team_a}  x  {scores.team_b}  Dupla B'
        self._text(surface, score, self._font_score, COLOR_TEXT, center=(640, 28))

        winners = state.round_state.trick_winners
        self._text(surface, 'Vazas', self._font_small, COLOR_TEXT_MUTED, midright=(920, 28))
        for index in range(3):
            center = (944 + index * 32, 28)
            if index < len(winners):
                label, color = TRICK_LABELS[winners[index]]
                pygame.draw.circle(surface, color, center, 13)
                self._text(surface, label, self._font_small, COLOR_SHADOW, center=center)
            else:
                pygame.draw.circle(surface, COLOR_TRUCO_EMPTY_SLOT, center, 13, 2)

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
        if player.is_human:
            self._draw_human_hand(surface, state, player, face_up)
            return

        size = BOT_CARD_SIZE
        any_open = any(face_up)
        step = size[0] + 8 if any_open else size[0] // 2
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

    def _draw_human_hand(
        self,
        surface: pygame.Surface,
        state: MatchState,
        player: PlayerState,
        face_up: list[bool],
    ) -> None:
        """Desenha as cartas do Gartô com destaque de seleção/hover e atalhos 1-3."""
        count = len(player.hand)
        if count == 0:
            return
        rects = self._human_card_rects(count)
        interactive = self._can_human_play(state)
        selected = min(self._selected_card, count - 1)

        for index, (card, is_open, rect) in enumerate(
            zip(player.hand, face_up, rects, strict=True)
        ):
            hit_rect = rect.union(rect.move(0, -CARD_HOVER_LIFT))
            is_active = interactive and (
                index == selected or hit_rect.collidepoint(self._mouse_pos)
            )
            draw_rect = rect.move(0, -CARD_HOVER_LIFT) if is_active else rect
            if is_open:
                manilha = card.rank == state.round_state.manilha_rank
                surface.blit(
                    self.assets.card(card, manilha=manilha, size=HAND_CARD_SIZE), draw_rect
                )
            else:
                surface.blit(self.assets.card_back(size=HAND_CARD_SIZE), draw_rect)

            if is_active:
                pygame.draw.rect(
                    surface,
                    COLOR_TEXT_HIGHLIGHT,
                    draw_rect.inflate(6, 6),
                    3,
                    border_radius=8,
                )
            if interactive:
                badge = pygame.Rect(draw_rect.left + 4, draw_rect.top + 4, 20, 20)
                pygame.draw.rect(surface, COLOR_HUD_BG, badge, border_radius=4)
                pygame.draw.rect(
                    surface,
                    COLOR_TEXT_HIGHLIGHT if is_active else COLOR_HUD_BORDER,
                    badge,
                    1,
                    border_radius=4,
                )
                self._text(
                    surface,
                    str(index + 1),
                    self._font_small,
                    COLOR_TEXT_HIGHLIGHT if is_active else COLOR_TEXT,
                    center=badge.center,
                )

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
        elif self._can_human_play(state):
            text = 'Sua vez · Clique na carta, use 1-3 ou Setas + Enter'
        elif state.phase is MatchPhase.PLAYING:
            text = f'Vez de {state.current_player.name}'
        else:
            text = ''
        if hand.is_iron_hand:
            text = f'Mão de Ferro (11 x 11): cartas no escuro · {text}'
        self._text(surface, text, self._font_name, COLOR_TEXT_HIGHLIGHT, center=(640, 706))

    def _draw_controls(self, surface: pygame.Surface, state: MatchState) -> None:
        """Desenha os botões contextuais no canto inferior direito."""
        for index, control in enumerate(self._build_controls(state)):
            rect = self._control_rect(index)
            hovered = control.enabled and rect.collidepoint(self._mouse_pos)
            if hovered:
                bg = COLOR_HUD_BUTTON_HOVER
                border = COLOR_TEXT_HIGHLIGHT
                fg = COLOR_TEXT_HIGHLIGHT
            elif control.enabled:
                bg = COLOR_HUD_BUTTON
                border = COLOR_HUD_BORDER
                fg = COLOR_TEXT
            else:
                bg = COLOR_HUD_BG
                border = COLOR_TRUCO_EMPTY_SLOT
                fg = COLOR_TRUCO_EMPTY_SLOT
            pygame.draw.rect(surface, bg, rect, border_radius=8)
            pygame.draw.rect(surface, border, rect, width=2 if hovered else 1, border_radius=8)
            self._text(surface, control.label, self._font_small, fg, center=rect.center)

    def _draw_banner(self, surface: pygame.Surface, message: str) -> None:
        """Aviso curto no centro da mesa com quem levou a vaza/mão.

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
            if self.assets.has_image(PORTRAITS, player.player_id):
                image = self.assets.portrait(player.player_id, size=PORTRAIT_SIZE)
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
