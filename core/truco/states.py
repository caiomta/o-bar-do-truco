"""Contratos de estado da partida, mão, jogadores, apostas e itens do Truco 2v2."""

from dataclasses import dataclass, field
from enum import StrEnum

from core.truco.bots import BotState, PartnerSignal
from core.truco.cards import Card, CardRank

BET_LADDER: tuple[int, ...] = (1, 3, 6, 9, 12)
WINNING_SCORE: int = 12


class TeamId(StrEnum):
    """Identificadores das duas duplas da mesa 2v2."""

    TEAM_A = 'team_a'
    TEAM_B = 'team_b'


class SeatPosition(StrEnum):
    """Posições dos quatro assentos ao redor da mesa."""

    BOTTOM = 'bottom'
    RIGHT = 'right'
    TOP = 'top'
    LEFT = 'left'


class TrucoResponse(StrEnum):
    """Respostas possíveis a um pedido de aumento de aposta."""

    ACCEPT = 'accept'
    FOLD = 'fold'
    RAISE = 'raise'


class TrickOutcome(StrEnum):
    """Resultado possível de cada vaza dentro de uma mão."""

    TEAM_A = 'team_a'
    TEAM_B = 'team_b'
    DRAW = 'draw'


class MatchPhase(StrEnum):
    """Fases do ciclo de vida de uma partida de Truco."""

    WAITING_START = 'waiting_start'
    PLAYING = 'playing'
    AWAITING_TRUCO_RESPONSE = 'awaiting_truco_response'
    AWAITING_HAND_OF_ELEVEN = 'awaiting_hand_of_eleven'
    HAND_FINISHED = 'hand_finished'
    MATCH_FINISHED = 'match_finished'


@dataclass(frozen=True)
class PlayedCard:
    """Associa uma carta jogada ao identificador do jogador responsável.

    Attributes:
        player_id: Identificador do jogador que jogou ou revelou a carta.
        card: Instância da carta associada.
    """

    player_id: str
    card: Card


@dataclass(frozen=True)
class TeamScores:
    """Placar geral das duas duplas na partida.

    Attributes:
        team_a: Pontuação atual da dupla A (Bartô e Parceiro).
        team_b: Pontuação atual da dupla B (Adversários).
    """

    team_a: int = 0
    team_b: int = 0

    def __post_init__(self) -> None:
        """Valida que as pontuações não são negativas.

        Raises:
            ValueError: Se alguma dupla tiver pontuação negativa.
        """
        if self.team_a < 0 or self.team_b < 0:
            raise ValueError('Team scores cannot be negative.')

    def for_team(self, team: TeamId) -> int:
        """Retorna a pontuação atual da dupla informada.

        Args:
            team: Identificador da dupla consultada.

        Returns:
            Quantidade de pontos da dupla.
        """
        return self.team_a if team is TeamId.TEAM_A else self.team_b

    def with_points_added(self, team: TeamId, points: int) -> 'TeamScores':
        """Retorna um novo placar somando pontos à dupla até o limite da partida.

        Args:
            team: Dupla que receberá os pontos.
            points: Quantidade de pontos não-negativa a somar.

        Returns:
            Nova instância imutável de ``TeamScores`` com o total atualizado.

        Raises:
            ValueError: Se ``points`` for negativo.
        """
        if points < 0:
            raise ValueError('Points to add cannot be negative.')
        if team is TeamId.TEAM_A:
            return TeamScores(
                team_a=min(WINNING_SCORE, self.team_a + points),
                team_b=self.team_b,
            )
        return TeamScores(
            team_a=self.team_a,
            team_b=min(WINNING_SCORE, self.team_b + points),
        )


@dataclass(frozen=True)
class PlayerState:
    """Snapshot imutável do estado de um jogador na mesa.

    Attributes:
        player_id: Identificador único do jogador.
        name: Nome de exibição do jogador na interface.
        team: Dupla à qual o jogador pertence.
        seat: Assento ocupado pelo jogador na tela.
        hand: Cartas atualmente na mão do jogador.
        is_human: Indica se o jogador é controlado pelo usuário.
        bot_state: Estado de comportamento quando o jogador for um bot.
    """

    player_id: str
    name: str
    team: TeamId
    seat: SeatPosition
    hand: tuple[Card, ...] = ()
    is_human: bool = False
    bot_state: BotState | None = None

    def __post_init__(self) -> None:
        """Valida consistência entre jogador humano e presença de ``bot_state``.

        Raises:
            ValueError: Se um jogador humano possuir ``bot_state`` definido.
        """
        if self.is_human and self.bot_state is not None:
            raise ValueError('Human player cannot have a bot_state.')


@dataclass(frozen=True)
class BetState:
    """Estado da aposta corrente na mão atual (1 / 3 / 6 / 9 / 12).

    Attributes:
        current_value: Pontos garantidos que a mão vale no momento.
        pending_value: Valor proposto aguardando resposta, se houver.
        requester_team: Última dupla que pediu aumento na mão.
        awaiting_response: Indica se há pedido de truco pendente de resposta.
    """

    current_value: int = 1
    pending_value: int | None = None
    requester_team: TeamId | None = None
    awaiting_response: bool = False

    def __post_init__(self) -> None:
        """Valida os valores permitidos e a consistência de pedido pendente.

        Raises:
            ValueError: Se os valores estiverem fora de ``BET_LADDER`` ou se
                ``awaiting_response`` estiver ativo sem valor e dupla solicitante.
        """
        if self.current_value not in BET_LADDER:
            raise ValueError(f'current_value must be in {BET_LADDER}.')
        if self.pending_value is not None and self.pending_value not in BET_LADDER:
            raise ValueError(f'pending_value must be in {BET_LADDER}.')
        if self.awaiting_response and (self.pending_value is None or self.requester_team is None):
            raise ValueError('awaiting_response requires pending_value and requester_team.')


@dataclass(frozen=True)
class RoundState:
    """Estado imutável da mão e das vazas em andamento.

    Attributes:
        hand_number: Número sequencial da mão na partida.
        trick_number: Número da vaza atual dentro da mão (1 a 3).
        vira: Carta vira sorteada para a mão atual.
        manilha_rank: Valor que atua como manilha na mão atual.
        table_cards: Cartas já jogadas na mesa na vaza corrente.
        trick_winners: Histórico de resultados das vazas já encerradas.
        bet: Estado atual da aposta da mão.
        is_hand_of_eleven: Indica se a mão de 11 está ativa.
        is_iron_hand: Indica se a mão de ferro (11 x 11) está ativa.
        last_signal: Último sinal enviado para o parceiro na mão.
        revealed_cards: Cartas de rivais reveladas por efeitos de itens.
    """

    hand_number: int = 0
    trick_number: int = 1
    vira: Card | None = None
    manilha_rank: CardRank | None = None
    table_cards: tuple[PlayedCard, ...] = ()
    trick_winners: tuple[TrickOutcome, ...] = ()
    bet: BetState = field(default_factory=BetState)
    is_hand_of_eleven: bool = False
    is_iron_hand: bool = False
    last_signal: PartnerSignal | None = None
    revealed_cards: tuple[PlayedCard, ...] = ()


@dataclass(frozen=True)
class ItemEffectContext:
    """Contexto de ativação passado ao aplicar um item especial no motor.

    Attributes:
        player_id: Identificador do jogador que acionou o item.
        target_player_id: Identificador opcional do jogador alvo do efeito.
        target_card_index: Índice opcional da carta alvo na mão do alvo.
    """

    player_id: str
    target_player_id: str | None = None
    target_card_index: int | None = None


@dataclass(frozen=True)
class ItemEffectResult:
    """Resultado estruturado da aplicação de um item especial no motor.

    Attributes:
        applied: Indica se o efeito do item foi aplicado com sucesso.
        item_id: Identificador do item acionado.
        message: Mensagem descritiva do resultado para log ou interface.
    """

    applied: bool
    item_id: str
    message: str


@dataclass(frozen=True)
class MatchState:
    """Snapshot completo e imutável da partida de Truco 2v2 para UI e bots.

    Attributes:
        players: Tupla ordenada dos quatro jogadores sentados à mesa.
        scores: Placar acumulado das duas duplas.
        current_turn_player_id: Identificador do jogador da vez.
        dealer_player_id: Identificador do jogador que deu as cartas.
        round_state: Estado detalhado da mão e vaza correntes.
        phase: Fase atual da partida.
        winner_team: Dupla vencedora quando a partida for encerrada.
    """

    players: tuple[PlayerState, ...]
    scores: TeamScores
    current_turn_player_id: str
    dealer_player_id: str
    round_state: RoundState
    phase: MatchPhase = MatchPhase.WAITING_START
    winner_team: TeamId | None = None

    @property
    def human_player(self) -> PlayerState | None:
        """Retorna o estado do jogador humano (Bartô), caso esteja na mesa."""
        for player in self.players:
            if player.is_human:
                return player
        return None

    @property
    def current_player(self) -> PlayerState:
        """Retorna o estado do jogador que detém o turno atual.

        Raises:
            ValueError: Se ``current_turn_player_id`` não corresponder a nenhum jogador.
        """
        return self.get_player(self.current_turn_player_id)

    @property
    def is_finished(self) -> bool:
        """Indica se a partida já atingiu a fase final."""
        return self.phase is MatchPhase.MATCH_FINISHED

    def get_player(self, player_id: str) -> PlayerState:
        """Busca um jogador na mesa pelo seu identificador.

        Args:
            player_id: Identificador único do jogador.

        Returns:
            Instância de ``PlayerState`` correspondente.

        Raises:
            ValueError: Se o jogador não existir na mesa atual.
        """
        for player in self.players:
            if player.player_id == player_id:
                return player
        raise ValueError(f'Unknown player_id: {player_id}')
