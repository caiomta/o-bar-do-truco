"""API pública de contratos, regras, motor real e mocks do Truco Paulista 2v2."""

from core.truco.betting import BetManager
from core.truco.bots import (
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
from core.truco.mock_engine import MockBotPolicy, MockDeck, MockTrucoEngine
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
    'BetManager',
    'BetState',
    'BotActionType',
    'BotDecision',
    'BotPolicy',
    'BotRole',
    'BotState',
    'Card',
    'CardRank',
    'CardSuit',
    'Deck',
    'ItemEffectContext',
    'ItemEffectResult',
    'MANILHA_BASE_STRENGTH',
    'MatchPhase',
    'MatchState',
    'MockBotPolicy',
    'MockDeck',
    'MockTrucoEngine',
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
    'TrucoEngine',
    'TrucoResponse',
    'WINNING_SCORE',
    'get_card_strength',
    'get_manilha_rank',
    'resolve_hand_winner',
    'resolve_trick_winner',
]
