"""Testes de integração do motor oficial ``PaulistaTrucoEngine``."""

import random
import unittest

from core.truco.bots import BotRole, BotState, PartnerSignal
from core.truco.cards import Card, CardRank, CardSuit, Deck
from core.truco.deck import PaulistaDeck
from core.truco.engine import TrucoEngine
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import (
    ItemEffectContext,
    MatchPhase,
    PlayerState,
    SeatPosition,
    TeamId,
    TeamScores,
    TrickOutcome,
    TrucoResponse,
)


class _ScriptedDeck:
    """Baralho determinístico configurável para cenários de regras e desempates."""

    def __init__(self, hands: tuple[tuple[Card, ...], ...], vira: Card) -> None:
        """Armazena mãos e carta vira fixas para entrega nas mãos."""
        self._hands = hands
        self._vira = vira

    def reset(self) -> None:
        """Mantém configuração fixa do roteiro de teste."""

    def shuffle(self) -> None:
        """Mantém ordem determinística do roteiro de teste."""

    def draw_vira(self) -> Card:
        """Retorna a carta vira configurada para o teste."""
        return self._vira

    def deal(
        self,
        player_count: int = 4,
        cards_per_player: int = 3,
    ) -> tuple[tuple[Card, ...], ...]:
        """Entrega as mãos pré-configuradas para os quatro jogadores."""
        del player_count, cards_per_player
        return self._hands


class PaulistaTrucoEngineTestCase(unittest.TestCase):
    """Valida o contrato ``TrucoEngine`` e todas as regras do Truco Paulista 2v2."""

    def test_engine_satisfies_protocol_and_initializes_valid_state(self) -> None:
        """Garante conformidade com ``TrucoEngine`` e estado inicial pronto."""
        engine = PaulistaTrucoEngine(deck=PaulistaDeck(rng=random.Random(7)))
        self.assertIsInstance(engine, TrucoEngine)
        self.assertIsInstance(engine._deck, Deck)

        state = engine.get_state()
        self.assertEqual(state.phase, MatchPhase.PLAYING)
        self.assertEqual(state.current_turn_player_id, 'barto')
        self.assertEqual(state.dealer_player_id, 'rival_2')
        self.assertEqual(state.round_state.hand_number, 1)
        self.assertEqual(state.round_state.trick_number, 1)
        self.assertIsNotNone(state.round_state.vira)
        self.assertIsInstance(state.round_state.manilha_rank, CardRank)

        dealt_cards = [card for player in state.players for card in player.hand]
        self.assertEqual(len(dealt_cards), 12)
        self.assertEqual(len(set(dealt_cards)), 12)
        self.assertNotIn(state.round_state.vira, dealt_cards)

    def test_trick_winner_leads_next_trick_and_manilha_beats_three(self) -> None:
        """Valida que manilha supera 3 e o vencedor da vaza inicia a próxima."""
        # Vira = 4 de Ouros -> Manilha = 5.
        vira = Card(CardRank.FOUR, CardSuit.DIAMONDS)
        hands = (
            (
                Card(CardRank.THREE, CardSuit.CLUBS),
                Card(CardRank.FOUR, CardSuit.SPADES),
                Card(CardRank.SIX, CardSuit.HEARTS),
            ),
            (
                Card(CardRank.FIVE, CardSuit.DIAMONDS),  # Manilha (Pica-fumo)
                Card(CardRank.FOUR, CardSuit.CLUBS),
                Card(CardRank.SEVEN, CardSuit.DIAMONDS),
            ),
            (
                Card(CardRank.TWO, CardSuit.SPADES),
                Card(CardRank.FIVE, CardSuit.CLUBS),  # Zap
                Card(CardRank.ACE, CardSuit.HEARTS),
            ),
            (
                Card(CardRank.KING, CardSuit.HEARTS),
                Card(CardRank.JACK, CardSuit.DIAMONDS),
                Card(CardRank.QUEEN, CardSuit.SPADES),
            ),
        )
        engine = PaulistaTrucoEngine(deck=_ScriptedDeck(hands=hands, vira=vira))

        # Vaza 1: rival_1 vence o 3 de barto usando 5 de Ouros (manilha).
        engine.play_card('barto', 0)
        engine.play_card('rival_1', 0)
        engine.play_card('partner', 0)
        state = engine.play_card('rival_2', 0)

        self.assertEqual(state.round_state.trick_winners, (TrickOutcome.TEAM_B,))
        self.assertEqual(state.current_turn_player_id, 'rival_1')

        # Vaza 2: rival_1 inicia e partner vence com Zap (5 de Paus).
        engine.play_card('rival_1', 0)
        engine.play_card('partner', 0)
        engine.play_card('rival_2', 0)
        state = engine.play_card('barto', 0)

        self.assertEqual(
            state.round_state.trick_winners,
            (TrickOutcome.TEAM_B, TrickOutcome.TEAM_A),
        )
        self.assertEqual(state.current_turn_player_id, 'partner')

        # Vaza 3: partner inicia e TEAM_A vence com Ás contra 7/Q/6 -> TEAM_A leva a mão.
        engine.play_card('partner', 0)
        engine.play_card('rival_2', 0)
        engine.play_card('barto', 0)
        state = engine.play_card('rival_1', 0)

        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(state.scores.team_a, 1)
        self.assertEqual(state.dealer_player_id, 'barto')

    def test_drawn_trick_keeps_starter_and_three_draws_award_zero_points(self) -> None:
        """Valida que empate mantém o líder anterior e 3 empates zeram a mão."""
        vira = Card(CardRank.FOUR, CardSuit.DIAMONDS)
        hands = (
            (
                Card(CardRank.ACE, CardSuit.DIAMONDS),
                Card(CardRank.KING, CardSuit.DIAMONDS),
                Card(CardRank.SEVEN, CardSuit.DIAMONDS),
            ),
            (
                Card(CardRank.ACE, CardSuit.SPADES),
                Card(CardRank.KING, CardSuit.SPADES),
                Card(CardRank.SEVEN, CardSuit.SPADES),
            ),
            (
                Card(CardRank.SIX, CardSuit.HEARTS),
                Card(CardRank.FOUR, CardSuit.HEARTS),
                Card(CardRank.FOUR, CardSuit.CLUBS),
            ),
            (
                Card(CardRank.SIX, CardSuit.CLUBS),
                Card(CardRank.FOUR, CardSuit.SPADES),
                Card(CardRank.SIX, CardSuit.DIAMONDS),
            ),
        )
        engine = PaulistaTrucoEngine(deck=_ScriptedDeck(hands=hands, vira=vira))

        for trick_idx in range(3):
            for player_id in ('barto', 'rival_1', 'partner', 'rival_2'):
                state = engine.play_card(player_id, 0)
            if trick_idx < 2:
                self.assertEqual(state.current_turn_player_id, 'barto')

        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(
            state.round_state.trick_winners,
            (TrickOutcome.DRAW, TrickOutcome.DRAW, TrickOutcome.DRAW),
        )
        self.assertEqual(state.scores.team_a, 0)
        self.assertEqual(state.scores.team_b, 0)

    def test_betting_ladder_raise_accept_fold_and_consecutive_guards(self) -> None:
        """Valida pedidos 1 -> 3 -> 6 -> 9 -> 12, corrida e bloqueio de dupla."""
        engine = PaulistaTrucoEngine(deck=PaulistaDeck(rng=random.Random(10)))

        state = engine.request_truco('barto')
        self.assertEqual(state.phase, MatchPhase.AWAITING_TRUCO_RESPONSE)
        self.assertEqual(state.round_state.bet.pending_value, 3)

        with self.assertRaises(ValueError):
            engine.play_card('barto', 0)
        with self.assertRaises(ValueError):
            engine.respond_truco('partner', TrucoResponse.ACCEPT)

        state = engine.respond_truco('rival_1', TrucoResponse.RAISE)
        self.assertEqual(state.round_state.bet.current_value, 3)
        self.assertEqual(state.round_state.bet.pending_value, 6)

        state = engine.respond_truco('partner', TrucoResponse.FOLD)
        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(state.scores.team_b, 3)
        self.assertEqual(state.scores.team_a, 0)

        # Nova mão: sobe até 12 e aceita.
        engine.start_hand()
        engine.request_truco('rival_2')  # 1 -> 3
        engine.respond_truco('barto', TrucoResponse.RAISE)  # 3 -> 6
        engine.respond_truco('rival_1', TrucoResponse.RAISE)  # 6 -> 9
        engine.respond_truco('partner', TrucoResponse.RAISE)  # 9 -> 12
        with self.assertRaises(ValueError):
            engine.respond_truco('rival_2', TrucoResponse.RAISE)

        state = engine.respond_truco('rival_2', TrucoResponse.ACCEPT)
        self.assertEqual(state.phase, MatchPhase.PLAYING)
        self.assertEqual(state.round_state.bet.current_value, 12)
        with self.assertRaises(ValueError):
            engine.request_truco('rival_2')

    def test_hand_of_eleven_accept_decline_and_iron_hand_rules(self) -> None:
        """Valida Mão de 11 (aceitar por 3, correr por 1) e Mão de Ferro (11 x 11)."""
        # Mão de 11 para TEAM_A aceita -> vale 3 e proíbe truco.
        accept_engine = PaulistaTrucoEngine(
            deck=PaulistaDeck(rng=random.Random(2)),
            initial_scores=TeamScores(team_a=11, team_b=8),
        )
        state = accept_engine.get_state()
        self.assertEqual(state.phase, MatchPhase.AWAITING_HAND_OF_ELEVEN)
        self.assertTrue(state.round_state.is_hand_of_eleven)
        self.assertFalse(state.round_state.is_iron_hand)

        with self.assertRaises(ValueError):
            accept_engine.play_card('barto', 0)
        with self.assertRaises(ValueError):
            accept_engine.respond_hand_of_eleven('rival_1', accept=True)

        state = accept_engine.respond_hand_of_eleven('barto', accept=True)
        self.assertEqual(state.phase, MatchPhase.PLAYING)
        self.assertEqual(state.round_state.bet.current_value, 3)
        with self.assertRaises(ValueError):
            accept_engine.request_truco('barto')

        # Mão de 11 recusada concede 1 ponto à dupla adversária e encerra a mão.
        decline_engine = PaulistaTrucoEngine(
            deck=PaulistaDeck(rng=random.Random(3)),
            initial_scores=TeamScores(team_a=11, team_b=10),
        )
        state = decline_engine.respond_hand_of_eleven('partner', accept=False)
        self.assertEqual(state.phase, MatchPhase.HAND_FINISHED)
        self.assertEqual(state.scores.team_a, 11)
        self.assertEqual(state.scores.team_b, 11)

        # Próxima mão com 11 x 11 ativa Mão de Ferro: joga direto sem pedido de truco.
        state = decline_engine.start_hand()
        self.assertEqual(state.phase, MatchPhase.PLAYING)
        self.assertTrue(state.round_state.is_iron_hand)
        self.assertFalse(state.round_state.is_hand_of_eleven)
        with self.assertRaises(ValueError):
            decline_engine.request_truco('rival_1')

    def test_full_match_reaches_twelve_rotates_dealer_and_clamps_score(self) -> None:
        """Simula partida completa de 0x0 até 12 pontos com rotação de carteador."""
        engine = PaulistaTrucoEngine(deck=PaulistaDeck(rng=random.Random(99)))
        expected_dealers = ('rival_2', 'barto', 'rival_1', 'partner')

        hand_count = 0
        while not engine.get_state().is_finished:
            state = engine.get_state()
            self.assertEqual(state.dealer_player_id, expected_dealers[hand_count % 4])

            if state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
                decision_player = 'barto' if state.scores.team_a == 11 else 'rival_1'
                engine.respond_hand_of_eleven(decision_player, accept=True)

            while engine.get_state().phase is MatchPhase.PLAYING:
                current_player_id = engine.get_state().current_turn_player_id
                engine.play_card(current_player_id, 0)

            hand_count += 1
            self.assertLess(hand_count, 50)
            if not engine.get_state().is_finished:
                engine.start_hand()

        final_state = engine.get_state()
        self.assertEqual(final_state.phase, MatchPhase.MATCH_FINISHED)
        self.assertIn(final_state.winner_team, (TeamId.TEAM_A, TeamId.TEAM_B))
        self.assertTrue(
            final_state.scores.team_a == 12 or final_state.scores.team_b == 12,
        )
        with self.assertRaises(ValueError):
            engine.start_hand()

    def test_signals_items_and_validation_guards(self) -> None:
        """Valida sinais ao parceiro, itens especiais e validação de entrada."""
        engine = PaulistaTrucoEngine(deck=PaulistaDeck(rng=random.Random(5)))

        state = engine.send_signal('barto', PartnerSignal.HAVE_MANILHA)
        self.assertEqual(state.round_state.last_signal, PartnerSignal.HAVE_MANILHA)
        partner = state.get_player('partner')
        assert partner.bot_state is not None
        self.assertEqual(partner.bot_state.pending_signal, PartnerSignal.HAVE_MANILHA)

        with self.assertRaises(ValueError):
            engine.send_signal('rival_2', PartnerSignal.WIN_FIRST)

        # Novo início de mão limpa sinal pendente do parceiro.
        state = engine.start_hand()
        partner_after_reset = state.get_player('partner')
        assert partner_after_reset.bot_state is not None
        self.assertIsNone(partner_after_reset.bot_state.pending_signal)

        # Item de revelar carta valida índice e atualiza revealed_cards.
        invalid_index = engine.apply_item(
            'baralho_marcado',
            ItemEffectContext(player_id='barto', target_player_id='rival_1', target_card_index=-1),
        )
        self.assertFalse(invalid_index.applied)

        revealed_result = engine.apply_item(
            'baralho_marcado',
            ItemEffectContext(player_id='barto', target_player_id='rival_1', target_card_index=1),
        )
        self.assertTrue(revealed_result.applied)
        self.assertEqual(len(engine.get_state().round_state.revealed_cards), 1)
        self.assertEqual(
            engine.get_state().round_state.revealed_cards[0].card,
            engine.get_state().get_player('rival_1').hand[1],
        )

        # Índice negativo ou turno incorreto em play_card levanta ValueError.
        with self.assertRaises(ValueError):
            engine.play_card('barto', -1)
        with self.assertRaises(ValueError):
            engine.play_card('rival_1', 0)

        # Jogadores inválidos na inicialização levantam ValueError.
        with self.assertRaises(ValueError):
            PaulistaTrucoEngine(
                players=(
                    PlayerState(
                        player_id='only_one',
                        name='Só Um',
                        team=TeamId.TEAM_A,
                        seat=SeatPosition.BOTTOM,
                        is_human=True,
                    ),
                ),
            )
        with self.assertRaises(ValueError):
            PaulistaTrucoEngine(
                players=(
                    PlayerState('p1', 'P1', TeamId.TEAM_A, SeatPosition.BOTTOM, is_human=True),
                    PlayerState(
                        'p2',
                        'P2',
                        TeamId.TEAM_A,
                        SeatPosition.RIGHT,
                        bot_state=BotState('p2', BotRole.PARTNER),
                    ),
                    PlayerState(
                        'p3',
                        'P3',
                        TeamId.TEAM_A,
                        SeatPosition.TOP,
                        bot_state=BotState('p3', BotRole.PARTNER),
                    ),
                    PlayerState(
                        'p4',
                        'P4',
                        TeamId.TEAM_B,
                        SeatPosition.LEFT,
                        bot_state=BotState('p4', BotRole.OPPONENT),
                    ),
                ),
            )


if __name__ == '__main__':
    unittest.main()
