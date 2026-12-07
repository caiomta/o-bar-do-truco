"""API pública de contratos e mocks do motor de Truco Paulista 2v2."""

from core.truco.bots import (
    BotActionType,
    BotDecision,
    BotPolicy,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import Card, CardRank, CardSuit, Deck
from core.truco.engine import TrucoEngine
from core.truco.mock_engine import MockBotPolicy, MockDeck, MockTrucoEngine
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
    'MatchPhase',
    'MatchState',
    'MockBotPolicy',
    'MockDeck',
    'MockTrucoEngine',
    'PartnerSignal',
    'PlayedCard',
    'PlayerState',
    'RoundState',
    'SeatPosition',
    'TeamId',
    'TeamScores',
    'TrickOutcome',
    'TrucoEngine',
    'TrucoResponse',
    'WINNING_SCORE',
]
