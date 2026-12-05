"""Testes de contrato para o protocolo TrucoEngine."""

import unittest

from core.truco.bots import PartnerSignal
from core.truco.cards import Card, CardRank, CardSuit
from core.truco.engine import TrucoEngine
from core.truco.states import (
    ItemEffectContext,
    ItemEffectResult,
    MatchState,
    RoundState,
    TeamId,
    TeamScores,
    TrucoResponse,
)


class _CompleteEngineStub:
    """Stub mínimo que implementa todos os métodos do protocolo TrucoEngine."""

    def __init__(self) -> None:
        """Inicializa um estado mínimo válido."""
        self._state = MatchState(
            players=(),
            scores=TeamScores(),
            current_turn_player_id='barto',
            dealer_player_id='rival_2',
            round_state=RoundState(),
        )

    def get_state(self) -> MatchState:
        """Retorna o estado atual da partida."""
        return self._state

    def start_hand(self) -> MatchState:
        """Inicia uma nova mão."""
        return self._state

    def deal_cards(self) -> tuple[tuple[Card, ...], ...]:
        """Distribui cartas para os jogadores."""
        return ()

    def draw_vira(self) -> tuple[Card, CardRank]:
        """Retorna vira e rank da manilha."""
        return (Card(rank=CardRank.FOUR, suit=CardSuit.CLUBS), CardRank.FIVE)

    def play_card(self, player_id: str, card_index: int) -> MatchState:
        """Registra uma jogada de carta."""
        return self._state

    def request_truco(self, player_id: str) -> MatchState:
        """Solicita aumento de aposta."""
        return self._state

    def respond_truco(self, player_id: str, response: TrucoResponse) -> MatchState:
        """Responde a um pedido de truco."""
        return self._state

    def resolve_trick(self) -> MatchState:
        """Resolve a vaza atual."""
        return self._state

    def award_points(self, team: TeamId, points: int) -> MatchState:
        """Atribui pontos a uma dupla."""
        return self._state

    def send_signal(self, player_id: str, signal: PartnerSignal) -> MatchState:
        """Envia sinal tático para o parceiro."""
        return self._state

    def apply_item(self, item_id: str, context: ItemEffectContext) -> ItemEffectResult:
        """Aplica um item especial no motor."""
        return ItemEffectResult(applied=True, item_id=item_id, message='Stub')


class _IncompleteEngineStub:
    """Stub incompleto que não atende ao contrato TrucoEngine."""

    def get_state(self) -> MatchState:
        """Retorna apenas o estado sem implementar os demais métodos."""
        return MatchState(
            players=(),
            scores=TeamScores(),
            current_turn_player_id='barto',
            dealer_player_id='rival_2',
            round_state=RoundState(),
        )


class TrucoEngineContractTestCase(unittest.TestCase):
    """Valida a conformidade em tempo de execução com o protocolo TrucoEngine."""

    def test_truco_engine_protocol_is_runtime_checkable(self) -> None:
        """Garante que TrucoEngine aceita implementações completas e rejeita parciais."""
        self.assertIsInstance(_CompleteEngineStub(), TrucoEngine)
        self.assertNotIsInstance(_IncompleteEngineStub(), TrucoEngine)

    def test_public_package_exports_all_primary_contracts(self) -> None:
        """Garante que core.truco reexporta todos os contratos e mocks principais."""
        from core.truco import (
            BotDecision,
            BotPolicy,
            BotState,
            Card,
            Deck,
            MatchState,
            MockTrucoEngine,
            PlayerState,
            RoundState,
            TrucoEngine,
        )

        self.assertTrue(
            all(
                symbol is not None
                for symbol in (
                    Card,
                    Deck,
                    PlayerState,
                    RoundState,
                    MatchState,
                    BotState,
                    BotDecision,
                    BotPolicy,
                    TrucoEngine,
                    MockTrucoEngine,
                )
            )
        )


if __name__ == '__main__':
    unittest.main()
