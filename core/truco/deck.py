"""Implementação oficial do baralho limpo de 40 cartas do Truco Paulista."""

import random

from core.truco.cards import Card, CardRank, CardSuit


class PaulistaDeck:
    """Baralho de Truco Paulista com 40 cartas e conformidade com o protocolo ``Deck``."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Inicializa o baralho com as 40 cartas válidas do Truco Paulista.

        Args:
            rng: Gerador pseudoaleatório opcional para embaralhamento determinístico.
        """
        self._rng = rng if rng is not None else random.Random()
        self._cards: list[Card] = []
        self.reset()

    @property
    def remaining_count(self) -> int:
        """Retorna a quantidade de cartas ainda disponíveis no baralho."""
        return len(self._cards)

    def reset(self) -> None:
        """Restaura o baralho completo com as 40 cartas sem alterar o RNG."""
        self._cards = [Card(rank=rank, suit=suit) for rank in CardRank for suit in CardSuit]

    def shuffle(self) -> None:
        """Embaralha as cartas atualmente disponíveis no baralho."""
        self._rng.shuffle(self._cards)

    def draw_vira(self) -> Card:
        """Retira e retorna a carta vira do topo do baralho.

        Returns:
            Carta vira sorteada para definir a manilha da mão.

        Raises:
            ValueError: Se o baralho estiver vazio.
        """
        if not self._cards:
            raise ValueError('Cannot draw vira from an empty deck.')
        return self._cards.pop()

    def draw_vira_excluding_rank(self, excluded_rank: CardRank | None) -> Card:
        """Retira e retorna uma vira com valor diferente da anterior, definindo a manilha da mão.

        Args:
            excluded_rank: Valor da vira anterior.

        Returns:
            A carta vira sorteada do baralho.

        Raises:
            ValueError: Se não houver carta com valor diferente no baralho.
        """
        if not self._cards:
            raise ValueError('Cannot draw vira from an empty deck.')
        if excluded_rank is None:
            return self.draw_vira()
        skipped: list[Card] = []
        while self._cards:
            candidate = self._cards.pop()
            if candidate.rank != excluded_rank:
                self._cards[:0] = skipped
                return candidate
            skipped.append(candidate)
        self._cards.extend(reversed(skipped))
        raise ValueError('No cards with a different rank in the deck.')

    def deal(
        self,
        player_count: int = 4,
        cards_per_player: int = 3,
    ) -> tuple[tuple[Card, ...], ...]:
        """Distribui mãos de cartas para os jogadores da mesa.

        Args:
            player_count: Quantidade de jogadores que receberão cartas.
            cards_per_player: Quantidade de cartas distribuídas por jogador.

        Returns:
            Tupla contendo a mão imutável de cada jogador.

        Raises:
            ValueError: Se as quantidades forem inválidas ou excederem o baralho.
        """
        if player_count < 1 or cards_per_player < 1:
            raise ValueError('player_count and cards_per_player must be positive integers.')
        required = player_count * cards_per_player
        if required > len(self._cards):
            raise ValueError(
                f'Not enough cards to deal {required}; only {len(self._cards)} remaining.'
            )

        hands: list[tuple[Card, ...]] = []
        for _ in range(player_count):
            hand = tuple(self._cards.pop() for _ in range(cards_per_player))
            hands.append(hand)
        return tuple(hands)
