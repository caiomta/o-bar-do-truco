"""Contratos base para cartas e baralho do Truco Paulista."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, runtime_checkable


class CardRank(StrEnum):
    """Valores válidos das cartas no baralho de Truco Paulista."""

    FOUR = '4'
    FIVE = '5'
    SIX = '6'
    SEVEN = '7'
    QUEEN = 'Q'
    JACK = 'J'
    KING = 'K'
    ACE = 'A'
    TWO = '2'
    THREE = '3'


class CardSuit(StrEnum):
    """Naipes válidos das cartas de Truco Paulista."""

    DIAMONDS = 'diamonds'
    SPADES = 'spades'
    HEARTS = 'hearts'
    CLUBS = 'clubs'


@dataclass(frozen=True)
class Card:
    """Representa uma carta imutável do baralho de Truco Paulista.

    Attributes:
        rank: Valor facial da carta.
        suit: Naipe da carta.
    """

    rank: CardRank
    suit: CardSuit


@runtime_checkable
class Deck(Protocol):
    """Contrato para um provedor de baralho de Truco Paulista."""

    def reset(self) -> None:
        """Restaura o baralho completo para o estado inicial da mão."""

    def shuffle(self) -> None:
        """Embaralha as cartas disponíveis no baralho."""

    def draw_vira(self) -> Card:
        """Retira e retorna a carta vira que define a manilha da mão.

        Returns:
            A carta vira sorteada do baralho.
        """

    def draw_vira_excluding_rank(self, excluded_rank: CardRank | None) -> Card:
        """Retira e retorna uma vira com valor diferente da anterior, definindo a manilha da mão.

        Args:
            excluded_rank: Valor da vira anterior.

        Returns:
            A carta vira sorteada do baralho.

        Raises:
            ValueError: Se não houver carta com valor diferente no baralho.
        """

    def deal(
        self,
        player_count: int = 4,
        cards_per_player: int = 3,
    ) -> tuple[tuple[Card, ...], ...]:
        """Distribui mãos de cartas para os jogadores da mesa.

        Args:
            player_count: Quantidade de jogadores na partida.
            cards_per_player: Quantidade de cartas entregues por jogador.

        Returns:
            Tupla contendo a mão (tupla de cartas) de cada jogador.
        """
