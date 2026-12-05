"""Testes unitários para o baralho oficial ``PaulistaDeck``."""

import random
import unittest

from core.truco.cards import Deck
from core.truco.deck import PaulistaDeck


class PaulistaDeckTestCase(unittest.TestCase):
    """Valida protocolo, distribuição sem repetição, vira e erros do baralho."""

    def test_implements_deck_protocol_and_contains_40_unique_cards(self) -> None:
        """Garante conformidade com ``Deck`` e exatamente 40 cartas únicas."""
        deck = PaulistaDeck(rng=random.Random(42))
        self.assertIsInstance(deck, Deck)
        self.assertEqual(deck.remaining_count, 40)

        all_cards = deck.deal(player_count=4, cards_per_player=10)
        flattened = [card for hand in all_cards for card in hand]
        self.assertEqual(len(flattened), 40)
        self.assertEqual(len(set(flattened)), 40)
        self.assertEqual(deck.remaining_count, 0)

    def test_seeded_shuffle_is_deterministic_and_deals_disjoint_hands_and_vira(self) -> None:
        """Garante determinismo com seed e 13 cartas distintas entre mãos e vira."""
        deck_a = PaulistaDeck(rng=random.Random(123))
        deck_b = PaulistaDeck(rng=random.Random(123))
        deck_a.shuffle()
        deck_b.shuffle()

        hands_a = deck_a.deal(player_count=4, cards_per_player=3)
        hands_b = deck_b.deal(player_count=4, cards_per_player=3)
        vira_a = deck_a.draw_vira()
        vira_b = deck_b.draw_vira()

        self.assertEqual(hands_a, hands_b)
        self.assertEqual(vira_a, vira_b)
        self.assertEqual(deck_a.remaining_count, 27)

        dealt_cards = [card for hand in hands_a for card in hand] + [vira_a]
        self.assertEqual(len(dealt_cards), 13)
        self.assertEqual(len(set(dealt_cards)), 13)

        deck_a.reset()
        self.assertEqual(deck_a.remaining_count, 40)

    def test_deck_rejects_invalid_deal_or_empty_draw(self) -> None:
        """Garante erros explícitos ao pedir cartas inválidas ou baralho vazio."""
        deck = PaulistaDeck()

        with self.assertRaises(ValueError):
            deck.deal(player_count=0, cards_per_player=3)

        with self.assertRaises(ValueError):
            deck.deal(player_count=4, cards_per_player=0)

        with self.assertRaises(ValueError):
            deck.deal(player_count=5, cards_per_player=9)

        deck.deal(player_count=4, cards_per_player=10)
        with self.assertRaises(ValueError):
            deck.draw_vira()


if __name__ == '__main__':
    unittest.main()
