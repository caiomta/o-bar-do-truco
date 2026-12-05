"""Testes unitários para o gerenciador de apostas ``BetManager``."""

import unittest

from core.truco.betting import BetManager
from core.truco.states import BetState, TeamId


class BetManagerTestCase(unittest.TestCase):
    """Valida a escada 1 -> 3 -> 6 -> 9 -> 12, aceites, corridas e bloqueios."""

    def test_full_betting_ladder_and_consecutive_team_block(self) -> None:
        """Percorre a escada inteira alternando as duplas e bloqueando repetição."""
        manager = BetManager()
        self.assertEqual(manager.state, BetState())
        self.assertTrue(manager.can_request_raise(TeamId.TEAM_A))
        self.assertTrue(manager.can_request_raise(TeamId.TEAM_B))

        # TEAM_A pede Truco (1 -> 3).
        bet = manager.request_raise(TeamId.TEAM_A)
        self.assertEqual(bet.current_value, 1)
        self.assertEqual(bet.pending_value, 3)
        self.assertEqual(bet.requester_team, TeamId.TEAM_A)
        self.assertTrue(bet.awaiting_response)
        self.assertFalse(manager.can_request_raise(TeamId.TEAM_A))
        self.assertTrue(manager.can_request_raise(TeamId.TEAM_B))

        with self.assertRaises(ValueError):
            manager.request_raise(TeamId.TEAM_A)

        # TEAM_B sobe para 6, TEAM_A sobe para 9, TEAM_B sobe para 12.
        bet = manager.request_raise(TeamId.TEAM_B)
        self.assertEqual((bet.current_value, bet.pending_value), (3, 6))

        bet = manager.request_raise(TeamId.TEAM_A)
        self.assertEqual((bet.current_value, bet.pending_value), (6, 9))

        bet = manager.request_raise(TeamId.TEAM_B)
        self.assertEqual((bet.current_value, bet.pending_value), (9, 12))
        self.assertFalse(manager.can_request_raise(TeamId.TEAM_A))
        self.assertFalse(manager.can_request_raise(TeamId.TEAM_B))

        with self.assertRaises(ValueError):
            manager.request_raise(TeamId.TEAM_A)

        accepted = manager.accept()
        self.assertEqual(accepted.current_value, 12)
        self.assertIsNone(accepted.pending_value)
        self.assertFalse(accepted.awaiting_response)

    def test_fold_returns_previous_current_value_and_reset_restores_one(self) -> None:
        """Valida que correr devolve o valor garantido anterior e reset zera aposta."""
        manager = BetManager()
        manager.request_raise(TeamId.TEAM_A)  # 1 -> 3
        manager.accept()
        manager.request_raise(TeamId.TEAM_B)  # 3 -> 6

        winner, points = manager.fold()
        self.assertEqual(winner, TeamId.TEAM_B)
        self.assertEqual(points, 3)
        self.assertFalse(manager.state.awaiting_response)
        self.assertIsNone(manager.state.pending_value)

        hand_of_eleven_bet = manager.set_current_value(3)
        self.assertEqual(hand_of_eleven_bet.current_value, 3)

        reset_bet = manager.reset()
        self.assertEqual(reset_bet, BetState())

    def test_accept_and_fold_reject_when_no_raise_is_pending(self) -> None:
        """Garante erro ao tentar aceitar ou correr sem aumento pendente."""
        manager = BetManager()

        with self.assertRaises(ValueError):
            manager.accept()

        with self.assertRaises(ValueError):
            manager.fold()


if __name__ == '__main__':
    unittest.main()
