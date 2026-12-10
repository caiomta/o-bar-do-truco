"""API pública de contratos, regras e motor do Truco Paulista 2v2."""

from core.truco.betting import BetManager
from core.truco.bot_policy import TrucoBotPolicy
from core.truco.bots import (
    BET_SIGNALS,
    CARD_SIGNALS,
    PARTNER_SIGNAL_ACK_SPEECHES,
    BotActionType,
    BotDecision,
    BotPolicy,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import Card, CardRank, CardSuit, Deck
from core.truco.deck import PaulistaDeck
from core.truco.engine import TrucoEngine
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.rules import (
    MANILHA_BASE_STRENGTH,
    RANK_ORDER,
    SUIT_STRENGTH,
    get_card_strength,
    get_manilha_rank,
    resolve_hand_winner,
    resolve_trick_winner,
)
from core.truco.states import (
    BET_LADDER,
    WINNING_SCORE,
    BetState,
    ItemEffectContext,
    ItemEffectResult,
    MatchPhase,
    MatchState,
    PlayedCard,
    PlayerState,
    RoundState,
    SeatPosition,
    TeamId,
    TeamScores,
    TrickOutcome,
    TrucoResponse,
)

__all__ = [
    'BET_LADDER',
    'BET_SIGNALS',
    'BetManager',
    'BetState',
    'BotActionType',
    'BotDecision',
    'BotPolicy',
    'BotRole',
    'BotState',
    'CARD_SIGNALS',
    'Card',
    'CardRank',
    'CardSuit',
    'Deck',
    'ItemEffectContext',
    'ItemEffectResult',
    'MANILHA_BASE_STRENGTH',
    'MatchPhase',
    'MatchState',
    'PARTNER_SIGNAL_ACK_SPEECHES',
    'PartnerSignal',
    'PaulistaDeck',
    'PaulistaTrucoEngine',
    'PlayedCard',
    'PlayerState',
    'RANK_ORDER',
    'RoundState',
    'SUIT_STRENGTH',
    'SeatPosition',
    'TeamId',
    'TeamScores',
    'TrickOutcome',
    'TrucoBotPolicy',
    'TrucoEngine',
    'TrucoResponse',
    'WINNING_SCORE',
    'get_card_strength',
    'get_manilha_rank',
    'resolve_hand_winner',
    'resolve_trick_winner',
]
