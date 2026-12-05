"""Testes de contrato para cartas e protocolo de baralho do Truco Paulista."""

import unittest
from dataclasses import FrozenInstanceError

from core.truco.cards import Card, CardRank, CardSuit, Deck


class _CompleteDeckStub:
    """Stub completo que implementa o contrato do protocolo Deck."""

    def reset(self) -> None:
        """Reinicia o baralho stub."""

    def shuffle(self) -> None:
        """Embaralha o baralho stub."""

    def draw_vira(self) -> Card:
        """Retorna uma carta vira fixa."""
        return Card(rank=CardRank.FOUR, suit=CardSuit.DIAMONDS)

    def deal(
        self,
        player_count: int = 4,
        cards_per_player: int = 3,
    ) -> tuple[tuple[Card, ...], ...]:
        """Distribui mãos fixas para os jogadores."""
        card = Card(rank=CardRank.ACE, suit=CardSuit.SPADES)
        return tuple(tuple(card for _ in range(cards_per_player)) for _ in range(player_count))


class _IncompleteDeckStub:
    """Stub incompleto que não implementa o contrato completo de Deck."""

    def reset(self) -> None:
        """Reinicia o baralho stub."""


class CardAndDeckContractTestCase(unittest.TestCase):
    """Valida os tipos de carta e o protocolo de baralho."""

    def test_card_rank_values_match_paulista_deck(self) -> None:
        """Garante os 10 valores oficiais do baralho de Truco Paulista."""
        ranks = [rank.value for rank in CardRank]
        self.assertEqual(ranks, ['4', '5', '6', '7', 'Q', 'J', 'K', 'A', '2', '3'])

    def test_card_suit_values_match_expected_suits(self) -> None:
        """Garante os 4 naipes do baralho."""
        suits = [suit.value for suit in CardSuit]
        self.assertEqual(suits, ['diamonds', 'spades', 'hearts', 'clubs'])

    def test_card_is_frozen_and_supports_value_equality(self) -> None:
        """Garante imutabilidade e igualdade estrutural de Card."""
        card_a = Card(rank=CardRank.THREE, suit=CardSuit.CLUBS)
        card_b = Card(rank=CardRank.THREE, suit=CardSuit.CLUBS)
        card_c = Card(rank=CardRank.TWO, suit=CardSuit.HEARTS)

        self.assertEqual(card_a, card_b)
        self.assertNotEqual(card_a, card_c)
        with self.assertRaises(FrozenInstanceError):
            card_a.rank = CardRank.FOUR  # type: ignore[misc]

    def test_deck_protocol_is_runtime_checkable(self) -> None:
        """Garante que Deck valida conformidade em tempo de execução."""
        self.assertIsInstance(_CompleteDeckStub(), Deck)
        self.assertNotIsInstance(_IncompleteDeckStub(), Deck)


if __name__ == '__main__':
    unittest.main()
