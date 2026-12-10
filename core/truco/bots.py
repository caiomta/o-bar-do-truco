"""Contratos de estado, decisão, sinais e política dos bots de Truco."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from core.truco.states import MatchState


class BotRole(StrEnum):
    """Papel desempenhado pelo bot na mesa de Truco 2v2."""

    PARTNER = 'partner'
    OPPONENT = 'opponent'
    BOSS = 'boss'


class BotArchetype(StrEnum):
    """Arquétipo comportamental que guia blefes, apostas e tiques do bot."""

    AGGRESSIVE = 'aggressive'
    CALCULATING = 'calculating'
    CHAOTIC = 'chaotic'
    BOSS = 'boss'


class BotActionType(StrEnum):
    """Tipos de ações possíveis decididas por um bot em seu turno."""

    PLAY_CARD = 'play_card'
    REQUEST_TRUCO = 'request_truco'
    ACCEPT_TRUCO = 'accept_truco'
    FOLD_TRUCO = 'fold_truco'
    RAISE_TRUCO = 'raise_truco'
    ACCEPT_HAND_OF_ELEVEN = 'accept_hand_of_eleven'
    FOLD_HAND_OF_ELEVEN = 'fold_hand_of_eleven'


class PartnerSignal(StrEnum):
    """Sinais táticos trocados entre o jogador humano e seu parceiro."""

    WIN_FIRST = 'win_first'
    HOLD_WEAK = 'hold_weak'
    CAN_TRUCO = 'can_truco'
    HAVE_MANILHA = 'have_manilha'


CARD_SIGNALS: tuple[PartnerSignal, ...] = (
    PartnerSignal.WIN_FIRST,
    PartnerSignal.HOLD_WEAK,
)
BET_SIGNALS: tuple[PartnerSignal, ...] = (
    PartnerSignal.CAN_TRUCO,
    PartnerSignal.HAVE_MANILHA,
)
PARTNER_SIGNAL_ACK_SPEECHES: dict[PartnerSignal, str] = {
    PartnerSignal.WIN_FIRST: 'Beleza, vou fazer a primeira.',
    PartnerSignal.HOLD_WEAK: 'Ok, vou segurar na tranquilidade.',
    PartnerSignal.CAN_TRUCO: 'Vou meter bronca!',
    PartnerSignal.HAVE_MANILHA: 'Oxe, simbora então.',
}


@dataclass(frozen=True)
class BotState:
    """Estado imutável de um bot durante a partida.

    Attributes:
        player_id: Identificador único do jogador controlado pelo bot.
        role: Papel do bot na mesa (parceiro, adversário ou chefe final).
        bluff_tendency: Tendência de blefe no intervalo [0.0, 1.0].
        is_bluffing: Indica se o bot está blefando no momento atual.
        speech_pool: Conjunto de falas disponíveis para o bot exibir na mesa.
        last_speech: Última fala emitida pelo bot para exibição na interface.
        pending_signal: Último sinal tático recebido aguardando consideração.
        archetype: Arquétipo comportamental opcional do bot.
        drunk_level: Nível de embriaguez no intervalo [0.0, 1.0].
        tell: Último tique visível exibido pelo bot na rodada.
    """

    player_id: str
    role: BotRole
    bluff_tendency: float = 0.0
    is_bluffing: bool = False
    speech_pool: tuple[str, ...] = ()
    last_speech: str | None = None
    pending_signal: PartnerSignal | None = None
    archetype: BotArchetype | None = None
    drunk_level: float = 0.0
    tell: str | None = None

    def __post_init__(self) -> None:
        """Valida que tendência de blefe e embriaguez estão no intervalo [0.0, 1.0].

        Raises:
            ValueError: Se ``bluff_tendency`` ou ``drunk_level`` estiverem fora de [0.0, 1.0].
        """
        # Garante que a tendência de blefe permaneça normalizada entre 0 e 1
        if not 0.0 <= self.bluff_tendency <= 1.0:
            raise ValueError('bluff_tendency must be between 0.0 and 1.0.')

        # Garante que o nível de embriaguez permaneça normalizado entre 0 e 1
        if not 0.0 <= self.drunk_level <= 1.0:
            raise ValueError('drunk_level must be between 0.0 and 1.0.')


@dataclass(frozen=True)
class BotDecision:
    """Resultado imutável da tomada de decisão de um bot.

    Attributes:
        action: Tipo de ação escolhida pelo bot.
        card_index: Índice da carta na mão quando a ação for ``PLAY_CARD``.
        speech: Fala opcional emitida pelo bot junto com a ação.
        is_bluff: Indica se a decisão tomada representa um blefe.
        tell: Tique visível opcional emitido junto com a decisão.
    """

    action: BotActionType
    card_index: int | None = None
    speech: str | None = None
    is_bluff: bool = False
    tell: str | None = None

    def __post_init__(self) -> None:
        """Valida a consistência entre o tipo de ação e o índice da carta.

        Raises:
            ValueError: Se a ação for ``PLAY_CARD`` sem índice não-negativo.
        """
        # Exige índice válido da mão sempre que a decisão for baixar uma carta
        if self.action is BotActionType.PLAY_CARD and (
            self.card_index is None or self.card_index < 0
        ):
            raise ValueError('card_index must be a non-negative integer for PLAY_CARD.')


@runtime_checkable
class BotPolicy(Protocol):
    """Contrato para políticas de decisão de bots no Truco 2v2."""

    def decide(self, match_state: MatchState, bot_state: BotState) -> BotDecision:
        """Calcula a próxima decisão do bot com base no estado atual da partida.

        Args:
            match_state: Snapshot atual e imutável da partida.
            bot_state: Estado próprio do bot que está tomando a decisão.

        Returns:
            Decisão estruturada com ação, índice opcional de carta, fala e tique.
        """
