"""Regras puras de força de cartas, manilhas e resolução de vazas no Truco Paulista."""

from core.truco.cards import Card, CardRank, CardSuit
from core.truco.states import PlayedCard, TeamId, TrickOutcome

RANK_ORDER: tuple[CardRank, ...] = tuple(CardRank)

SUIT_STRENGTH: dict[CardSuit, int] = {
    CardSuit.DIAMONDS: 1,
    CardSuit.SPADES: 2,
    CardSuit.HEARTS: 3,
    CardSuit.CLUBS: 4,
}

MANILHA_BASE_STRENGTH: int = 100


def get_manilha_rank(vira: Card) -> CardRank:
    """Calcula o valor da manilha circular imediatamente superior à carta vira.

    Args:
        vira: Carta vira sorteada para a mão atual.

    Returns:
        Valor ``CardRank`` que atua como manilha na mão.
    """
    next_index = (RANK_ORDER.index(vira.rank) + 1) % len(RANK_ORDER)
    return RANK_ORDER[next_index]


def get_card_strength(card: Card, manilha_rank: CardRank) -> int:
    """Calcula a força comparativa de uma carta considerando a manilha ativa.

    Manilhas recebem peso base 100 somado à força do naipe
    (Ouros < Espadas < Copas < Paus). Cartas comuns seguem a ordem paulista.

    Args:
        card: Carta avaliada.
        manilha_rank: Valor definido como manilha na mão atual.

    Returns:
        Valor inteiro comparável representando a força da carta.
    """
    if card.rank is manilha_rank:
        return MANILHA_BASE_STRENGTH + SUIT_STRENGTH[card.suit]
    return RANK_ORDER.index(card.rank)


def resolve_trick_winner(
    table_cards: tuple[PlayedCard, ...],
    manilha_rank: CardRank,
    player_teams: dict[str, TeamId],
) -> tuple[TrickOutcome, str | None]:
    """Determina o resultado da vaza atual e o jogador vencedor, se houver.

    Args:
        table_cards: Cartas jogadas na mesa em ordem de jogada.
        manilha_rank: Valor da manilha vigente na mão.
        player_teams: Mapeamento de ``player_id`` para a respectiva dupla.

    Returns:
        Par ``(outcome, winner_player_id)``, onde ``winner_player_id`` é ``None``
        em caso de empate entre as duas duplas.

    Raises:
        ValueError: Se ``table_cards`` estiver vazio.
    """
    if not table_cards:
        raise ValueError('Cannot resolve trick winner without played cards.')

    scored_cards = [
        (
            played.player_id,
            player_teams[played.player_id],
            get_card_strength(played.card, manilha_rank),
        )
        for played in table_cards
    ]
    max_strength = max(strength for _, _, strength in scored_cards)
    top_entries = [
        (player_id, team) for player_id, team, strength in scored_cards if strength == max_strength
    ]
    top_teams = {team for _, team in top_entries}

    if len(top_teams) > 1:
        return (TrickOutcome.DRAW, None)

    winning_player_id, winning_team = top_entries[0]
    outcome = TrickOutcome.TEAM_A if winning_team is TeamId.TEAM_A else TrickOutcome.TEAM_B
    return (outcome, winning_player_id)


def resolve_hand_winner(trick_winners: tuple[TrickOutcome, ...]) -> TeamId | None:
    """Aplica a regra oficial de melhor de 3 vazas e empates do Truco Paulista.

    Regras aplicadas:
    - 2 vitórias: vence a dupla que alcançou 2 vazas.
    - Empate na 1ª vaza: quem vencer a 2ª vaza leva a mão.
    - Vitória na 1ª e empate na 2ª: quem venceu a 1ª vaza leva a mão.
    - Empate nas 2 primeiras: quem vencer a 3ª vaza leva a mão.
    - Vitória na 1ª, derrota na 2ª e empate na 3ª: quem venceu a 1ª leva a mão.
    - Empate em todas as 3 vazas: ninguém pontua (retorna ``None``).

    Args:
        trick_winners: Sequência de resultados das vazas já encerradas.

    Returns:
        ``TeamId`` da dupla vencedora, ou ``None`` se a mão ainda não terminou
        ou terminou empatada após 3 vazas.
    """
    if len(trick_winners) < 2:
        return None

    if trick_winners.count(TrickOutcome.TEAM_A) >= 2:
        return TeamId.TEAM_A
    if trick_winners.count(TrickOutcome.TEAM_B) >= 2:
        return TeamId.TEAM_B

    first, second = trick_winners[0], trick_winners[1]
    if first is TrickOutcome.DRAW and second is not TrickOutcome.DRAW:
        return TeamId.TEAM_A if second is TrickOutcome.TEAM_A else TeamId.TEAM_B
    if first is not TrickOutcome.DRAW and second is TrickOutcome.DRAW:
        return TeamId.TEAM_A if first is TrickOutcome.TEAM_A else TeamId.TEAM_B

    if len(trick_winners) == 3:
        third = trick_winners[2]
        if third is TrickOutcome.TEAM_A:
            return TeamId.TEAM_A
        if third is TrickOutcome.TEAM_B:
            return TeamId.TEAM_B
        if first is not TrickOutcome.DRAW:
            return TeamId.TEAM_A if first is TrickOutcome.TEAM_A else TeamId.TEAM_B

    return None
