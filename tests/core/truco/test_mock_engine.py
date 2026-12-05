"""Testes de comportamento para os mocks determinísticos e interativos do motor."""

import unittest

from core.truco.bots import (
    BotActionType,
    BotPolicy,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import Card, CardRank, Deck
from core.truco.engine import TrucoEngine
from core.truco.mock_engine import MockBotPolicy, MockDeck, MockTrucoEngine
from core.truco.states import (
    ItemEffectContext,
    MatchPhase,
    TeamId,
    TrickOutcome,
    TrucoResponse,
)


class MockDeckAndBotPolicyTestCase(unittest.TestCase):
    """Valida os stubs MockDeck e MockBotPolicy."""

    def test_mock_deck_implements_protocol_and_deals_four_hands(self) -> None:
        """Garante que MockDeck entrega 4 mãos de 3 cartas e uma vira."""
        deck = MockDeck()
        self.assertIsInstance(deck, Deck)

        deck.reset()
        deck.shuffle()
        hands = deck.deal(player_count=4, cards_per_player=3)
        vira = deck.draw_vira()

        self.assertEqual(len(hands), 4)
        for hand in hands:
            self.assertEqual(len(hand), 3)
            for card in hand:
                self.assertIsInstance(card, Card)
        self.assertIsInstance(vira, Card)

    def test_mock_bot_policy_returns_valid_decision_and_portuguese_speech(self) -> None:
        """Garante decisão válida e fala em português sem tema de bebedeira."""
        engine = MockTrucoEngine()
        policy = MockBotPolicy()
        self.assertIsInstance(policy, BotPolicy)

        bot_state = BotState(
            player_id='rival_1',
            role=BotRole.OPPONENT,
            speech_pool=('Truco, marreco!', 'Essa rodada já é nossa!'),
        )
        decision = policy.decide(engine.get_state(), bot_state)

        self.assertEqual(decision.action, BotActionType.PLAY_CARD)
        self.assertEqual(decision.card_index, 0)
        self.assertIsInstance(decision.speech, str)
        self.assertIn(decision.speech, bot_state.speech_pool)


class MockTrucoEngineTestCase(unittest.TestCase):
    """Valida o estado inicial e os fluxos interativos de MockTrucoEngine."""

    def test_ui_can_read_valid_initial_match_state_immediately(self) -> None:
        """Garante o critério de aceitação da equipe de UI logo após instanciar."""
        engine = MockTrucoEngine()
        self.assertIsInstance(engine, TrucoEngine)

        state = engine.get_state()
        human = state.human_player

        self.assertIsNotNone(human)
        assert human is not None
        self.assertEqual(human.player_id, 'barto')
        self.assertEqual(len(human.hand), 3)
        self.assertEqual(state.round_state.table_cards, ())
        self.assertIsNotNone(state.round_state.vira)
        self.assertIsInstance(state.round_state.manilha_rank, CardRank)
        self.assertEqual(state.scores.team_a, 0)
        self.assertEqual(state.scores.team_b, 0)
        self.assertEqual(state.current_turn_player_id, 'barto')
        self.assertEqual(state.current_player.player_id, 'barto')
        self.assertEqual(state.phase, MatchPhase.PLAYING)

    def test_play_card_moves_card_to_table_and_advances_turns_clockwise(self) -> None:
        """Valida sequência de turnos e auto-resolução na quarta carta da vaza."""
        engine = MockTrucoEngine(mock_trick_outcomes=(TrickOutcome.TEAM_A,))
        initial_barto_card = engine.get_state().human_player.hand[0]

        state = engine.play_card('barto', 0)
        self.assertEqual(len(state.human_player.hand), 2)
        self.assertEqual(len(state.round_state.table_cards), 1)
        self.assertEqual(state.round_state.table_cards[0].card, initial_barto_card)
        self.assertEqual(state.current_turn_player_id, 'rival_1')

        state = engine.play_card('rival_1', 0)
        self.assertEqual(state.current_turn_player_id, 'partner')

        state = engine.play_card('partner', 0)
        self.assertEqual(state.current_turn_player_id, 'rival_2')

        # A quarta carta dispara resolve_trick() automaticamente.
        state = engine.play_card('rival_2', 0)
        self.assertEqual(state.round_state.table_cards, ())
        self.assertEqual(state.round_state.trick_winners, (TrickOutcome.TEAM_A,))
        self.assertEqual(state.round_state.trick_number, 2)

    def test_play_card_rejects_invalid_turn_index_or_phase(self) -> None:
        """Garante validação de turno, índice de carta e fase de aposta."""
        engine = MockTrucoEngine()

        with self.assertRaises(ValueError):
            engine.play_card('rival_1', 0)

        with self.assertRaises(ValueError):
            engine.play_card('barto', 99)

        with self.assertRaises(ValueError):
            engine.play_card('barto', -1)

        engine.request_truco('barto')
        with self.assertRaises(ValueError):
            engine.play_card('barto', 0)

    def test_resolve_trick_requires_four_cards_and_handles_ties_and_wins(self) -> None:
        """Valida erro com mesa incompleta e resolução configurável de empates."""
        engine = MockTrucoEngine()
        with self.assertRaises(ValueError):
            engine.resolve_trick()

        # Empate na 1ª e vitória de TEAM_A na 2ª encerra a mão para TEAM_A.
        draw_then_a = MockTrucoEngine(
            mock_trick_outcomes=(TrickOutcome.DRAW, TrickOutcome.TEAM_A),
        )
        for _ in range(2):
            for player_id in ('barto', 'rival_1', 'partner', 'rival_2'):
                draw_then_a.play_card(player_id, 0)
        state = draw_then_a.get_state()
        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(state.scores.team_a, 1)

        # Vitória de TEAM_A na 1ª e empate na 2ª encerra a mão para TEAM_A.
        a_then_draw = MockTrucoEngine(
            mock_trick_outcomes=(TrickOutcome.TEAM_A, TrickOutcome.DRAW),
        )
        for _ in range(2):
            for player_id in ('barto', 'rival_1', 'partner', 'rival_2'):
                a_then_draw.play_card(player_id, 0)
        self.assertEqual(a_then_draw.get_state().phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(a_then_draw.get_state().scores.team_a, 1)

        # Três empates encerram a mão sem pontuar.
        all_draws = MockTrucoEngine(
            mock_trick_outcomes=(
                TrickOutcome.DRAW,
                TrickOutcome.DRAW,
                TrickOutcome.DRAW,
            ),
        )
        for _ in range(3):
            for player_id in ('barto', 'rival_1', 'partner', 'rival_2'):
                all_draws.play_card(player_id, 0)
        self.assertEqual(all_draws.get_state().phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(all_draws.get_state().scores.team_a, 0)
        self.assertEqual(all_draws.get_state().scores.team_b, 0)

        # Duas vitórias seguidas de TEAM_B somam pontos a TEAM_B.
        team_b_wins = MockTrucoEngine(
            mock_trick_outcomes=(TrickOutcome.TEAM_B, TrickOutcome.TEAM_B),
        )
        for _ in range(2):
            for player_id in ('barto', 'rival_1', 'partner', 'rival_2'):
                team_b_wins.play_card(player_id, 0)
        self.assertEqual(team_b_wins.get_state().scores.team_b, 1)

    def test_truco_betting_ladder_accept_raise_fold_and_guards(self) -> None:
        """Valida toda a escada 1 -> 3 -> 6 -> 9 -> 12 e bloqueios de dupla."""
        engine = MockTrucoEngine()

        # Bartô (TEAM_A) pede truco (1 -> 3).
        state = engine.request_truco('barto')
        self.assertEqual(state.phase, MatchPhase.AWAITING_TRUCO_RESPONSE)
        self.assertEqual(state.round_state.bet.current_value, 1)
        self.assertEqual(state.round_state.bet.pending_value, 3)
        self.assertEqual(state.round_state.bet.requester_team, TeamId.TEAM_A)

        # Mesma dupla não pode pedir em sequência nem responder ao próprio pedido.
        with self.assertRaises(ValueError):
            engine.request_truco('partner')
        with self.assertRaises(ValueError):
            engine.respond_truco('partner', TrucoResponse.ACCEPT)

        # Rival (TEAM_B) sobe para 6, TEAM_A sobe para 9, TEAM_B sobe para 12.
        state = engine.respond_truco('rival_1', TrucoResponse.RAISE)
        self.assertEqual(state.round_state.bet.current_value, 3)
        self.assertEqual(state.round_state.bet.pending_value, 6)
        self.assertEqual(state.round_state.bet.requester_team, TeamId.TEAM_B)

        state = engine.respond_truco('barto', TrucoResponse.RAISE)
        self.assertEqual(state.round_state.bet.current_value, 6)
        self.assertEqual(state.round_state.bet.pending_value, 9)

        state = engine.respond_truco('rival_2', TrucoResponse.RAISE)
        self.assertEqual(state.round_state.bet.current_value, 9)
        self.assertEqual(state.round_state.bet.pending_value, 12)

        # Não há nível acima de 12 para subir.
        with self.assertRaises(ValueError):
            engine.respond_truco('barto', TrucoResponse.RAISE)

        # TEAM_A aceita 12 pontos e retoma o jogo.
        state = engine.respond_truco('barto', TrucoResponse.ACCEPT)
        self.assertEqual(state.round_state.bet.current_value, 12)
        self.assertIsNone(state.round_state.bet.pending_value)
        self.assertFalse(state.round_state.bet.awaiting_response)
        self.assertEqual(state.phase, MatchPhase.PLAYING)

        # Já no teto (12), ninguém pode pedir aumento.
        with self.assertRaises(ValueError):
            engine.request_truco('rival_1')

    def test_fold_awards_current_value_and_finishes_hand(self) -> None:
        """Valida que correr entrega os pontos atuais à dupla solicitante."""
        engine = MockTrucoEngine()
        engine.request_truco('rival_1')  # 1 -> 3 (TEAM_B)
        state = engine.respond_truco('barto', TrucoResponse.FOLD)

        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(state.scores.team_b, 1)
        self.assertEqual(state.scores.team_a, 0)

    def test_award_points_reaches_twelve_and_finishes_match(self) -> None:
        """Valida encerramento da partida aos 12 pontos e bloqueio de nova mão."""
        engine = MockTrucoEngine()
        state = engine.award_points(TeamId.TEAM_A, 12)

        self.assertEqual(state.scores.team_a, 12)
        self.assertTrue(state.is_finished)
        self.assertEqual(state.phase, MatchPhase.MATCH_FINISHED)
        self.assertEqual(state.winner_team, TeamId.TEAM_A)

        with self.assertRaises(ValueError):
            engine.start_hand()

    def test_send_signal_and_apply_item_hooks(self) -> None:
        """Valida os hooks M2 de sinais do parceiro e aplicação de itens."""
        engine = MockTrucoEngine()

        state = engine.send_signal('barto', PartnerSignal.CAN_TRUCO)
        self.assertEqual(state.round_state.last_signal, PartnerSignal.CAN_TRUCO)
        partner = state.get_player('partner')
        assert partner.bot_state is not None
        self.assertEqual(partner.bot_state.pending_signal, PartnerSignal.CAN_TRUCO)

        with self.assertRaises(ValueError):
            engine.send_signal('rival_1', PartnerSignal.WIN_FIRST)

        # Item inválido ou jogador desconhecido lança ValueError.
        with self.assertRaises(ValueError):
            engine.apply_item('', ItemEffectContext(player_id='barto'))
        with self.assertRaises(ValueError):
            engine.apply_item('oculos_nerd', ItemEffectContext(player_id='inexistente'))

        # Item de revelar carta popula revealed_cards no mock.
        result = engine.apply_item(
            'oculos_nerd',
            ItemEffectContext(
                player_id='barto',
                target_player_id='rival_1',
                target_card_index=0,
            ),
        )
        self.assertTrue(result.applied)
        self.assertEqual(result.item_id, 'oculos_nerd')
        self.assertEqual(len(engine.get_state().round_state.revealed_cards), 1)
        self.assertEqual(
            engine.get_state().round_state.revealed_cards[0].player_id,
            'rival_1',
        )


if __name__ == '__main__':
    unittest.main()
