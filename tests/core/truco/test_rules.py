"""Testes unitários para regras puras de cartas, manilhas, vazas e mãos."""

import unittest

from core.truco.cards import Card, CardRank, CardSuit
from core.truco.rules import (
    RANK_ORDER,
    get_card_strength,
    get_manilha_rank,
    resolve_hand_winner,
    resolve_trick_winner,
)
from core.truco.states import PlayedCard, TeamId, TrickOutcome


class PaulistaRulesTestCase(unittest.TestCase):
    """Valida cálculo de manilha, força das cartas e desempates oficiais."""

    def test_get_manilha_rank_wraps_around_all_ten_ranks(self) -> None:
        """Garante a manilha circular em todos os 10 valores, incluindo 3 -> 4."""
        expected_pairs = [
            (CardRank.FOUR, CardRank.FIVE),
            (CardRank.FIVE, CardRank.SIX),
            (CardRank.SIX, CardRank.SEVEN),
            (CardRank.SEVEN, CardRank.QUEEN),
            (CardRank.QUEEN, CardRank.JACK),
            (CardRank.JACK, CardRank.KING),
            (CardRank.KING, CardRank.ACE),
            (CardRank.ACE, CardRank.TWO),
            (CardRank.TWO, CardRank.THREE),
            (CardRank.THREE, CardRank.FOUR),
        ]
        for vira_rank, expected_manilha in expected_pairs:
            vira = Card(rank=vira_rank, suit=CardSuit.DIAMONDS)
            self.assertEqual(get_manilha_rank(vira), expected_manilha)

    def test_card_strength_orders_base_ranks_and_manilha_suits(self) -> None:
        """Valida ordem base 4..3 e desempate de manilhas por naipe (Ouros < Paus)."""
        manilha_rank = CardRank.FIVE
        base_strengths = [
            get_card_strength(Card(rank=rank, suit=CardSuit.SPADES), manilha_rank)
            for rank in RANK_ORDER
            if rank is not manilha_rank
        ]
        self.assertEqual(base_strengths, sorted(base_strengths))
        self.assertEqual(len(set(base_strengths)), len(base_strengths))

        # Cartas comuns de mesmo valor empatam independentemente do naipe.
        self.assertEqual(
            get_card_strength(Card(rank=CardRank.THREE, suit=CardSuit.DIAMONDS), manilha_rank),
            get_card_strength(Card(rank=CardRank.THREE, suit=CardSuit.CLUBS), manilha_rank),
        )

        # Manilhas superam o 3 e obedecem Ouros < Espadas < Copas < Paus.
        three_strength = get_card_strength(
            Card(rank=CardRank.THREE, suit=CardSuit.CLUBS),
            manilha_rank,
        )
        ouros = get_card_strength(Card(rank=manilha_rank, suit=CardSuit.DIAMONDS), manilha_rank)
        espadas = get_card_strength(Card(rank=manilha_rank, suit=CardSuit.SPADES), manilha_rank)
        copas = get_card_strength(Card(rank=manilha_rank, suit=CardSuit.HEARTS), manilha_rank)
        paus = get_card_strength(Card(rank=manilha_rank, suit=CardSuit.CLUBS), manilha_rank)

        self.assertLess(three_strength, ouros)
        self.assertLess(ouros, espadas)
        self.assertLess(espadas, copas)
        self.assertLess(copas, paus)

    def test_resolve_trick_winner_handles_wins_teammate_ties_and_draws(self) -> None:
        """Valida vitória por força, empate entre parceiros e empate entre duplas."""
        player_teams = {
            'barto': TeamId.TEAM_A,
            'rival_1': TeamId.TEAM_B,
            'partner': TeamId.TEAM_A,
            'rival_2': TeamId.TEAM_B,
        }
        manilha = CardRank.FIVE

        # Zap (5 de Paus) vence até mesmo Espadilha e 3.
        zap_table = (
            PlayedCard('barto', Card(CardRank.THREE, CardSuit.HEARTS)),
            PlayedCard('rival_1', Card(CardRank.FIVE, CardSuit.SPADES)),
            PlayedCard('partner', Card(CardRank.FIVE, CardSuit.CLUBS)),
            PlayedCard('rival_2', Card(CardRank.ACE, CardSuit.DIAMONDS)),
        )
        self.assertEqual(
            resolve_trick_winner(zap_table, manilha, player_teams),
            (TrickOutcome.TEAM_A, 'partner'),
        )

        # Empate entre dois jogadores da mesma dupla conta vitória da dupla.
        teammate_tie = (
            PlayedCard('barto', Card(CardRank.THREE, CardSuit.DIAMONDS)),
            PlayedCard('rival_1', Card(CardRank.TWO, CardSuit.CLUBS)),
            PlayedCard('partner', Card(CardRank.THREE, CardSuit.CLUBS)),
            PlayedCard('rival_2', Card(CardRank.ACE, CardSuit.HEARTS)),
        )
        self.assertEqual(
            resolve_trick_winner(teammate_tie, manilha, player_teams),
            (TrickOutcome.TEAM_A, 'barto'),
        )

        # Empate da maior carta entre duplas adversárias gera empate (cango).
        opposing_tie = (
            PlayedCard('barto', Card(CardRank.THREE, CardSuit.DIAMONDS)),
            PlayedCard('rival_1', Card(CardRank.THREE, CardSuit.SPADES)),
            PlayedCard('partner', Card(CardRank.FOUR, CardSuit.CLUBS)),
            PlayedCard('rival_2', Card(CardRank.SIX, CardSuit.HEARTS)),
        )
        self.assertEqual(
            resolve_trick_winner(opposing_tie, manilha, player_teams),
            (TrickOutcome.DRAW, None),
        )

        with self.assertRaises(ValueError):
            resolve_trick_winner((), manilha, player_teams)

    def test_resolve_hand_winner_covers_all_official_best_of_three_cases(self) -> None:
        """Valida todas as combinações oficiais de melhor de 3 e cangos."""
        # Menos de 2 vazas nunca define vencedor.
        self.assertIsNone(resolve_hand_winner(()))
        self.assertIsNone(resolve_hand_winner((TrickOutcome.TEAM_A,)))

        # 2 vitórias diretas.
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.TEAM_A, TrickOutcome.TEAM_A)),
            TeamId.TEAM_A,
        )
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.TEAM_B, TrickOutcome.TEAM_A, TrickOutcome.TEAM_B)),
            TeamId.TEAM_B,
        )

        # Empate na 1ª: quem ganha a 2ª leva.
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.DRAW, TrickOutcome.TEAM_B)),
            TeamId.TEAM_B,
        )

        # Vitória na 1ª e empate na 2ª: quem ganhou a 1ª leva.
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.TEAM_A, TrickOutcome.DRAW)),
            TeamId.TEAM_A,
        )

        # Empate nas duas primeiras: quem ganha a 3ª leva.
        self.assertIsNone(resolve_hand_winner((TrickOutcome.DRAW, TrickOutcome.DRAW)))
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.DRAW, TrickOutcome.DRAW, TrickOutcome.TEAM_A)),
            TeamId.TEAM_A,
        )

        # 1ª e 2ª divididas e empate na 3ª: quem ganhou a 1ª leva.
        self.assertIsNone(resolve_hand_winner((TrickOutcome.TEAM_A, TrickOutcome.TEAM_B)))
        self.assertEqual(
            resolve_hand_winner((TrickOutcome.TEAM_B, TrickOutcome.TEAM_A, TrickOutcome.DRAW)),
            TeamId.TEAM_B,
        )

        # Três empates: ninguém pontua.
        self.assertIsNone(
            resolve_hand_winner((TrickOutcome.DRAW, TrickOutcome.DRAW, TrickOutcome.DRAW)),
        )


if __name__ == '__main__':
    unittest.main()
