"""Cartas de Truco Paulista em pixel art: frente, verso e destaque de manilha.

A carta é desenhada numa grade de 24x34 pixels e ampliada 4x (96x136).
Naipes vermelhos (Ouros, Copas) e pretos (Espadas, Paus) seguem o baralho
tradicional. Figuras (Q, J, K) trazem dama, valete e rei ilustrados em meio
corpo, espelhados de ponta-cabeça, dentro de uma moldura dourada.
"""

from __future__ import annotations

import pygame

from core.truco.cards import Card, CardRank, CardSuit
from ui.pixel_art import PALETTE, ColorRGB, Grid

CARD_GRID_SIZE = (24, 34)
CARD_SCALE = 4
CARD_SIZE = (CARD_GRID_SIZE[0] * CARD_SCALE, CARD_GRID_SIZE[1] * CARD_SCALE)

RED_SUITS = frozenset({CardSuit.DIAMONDS, CardSuit.HEARTS})
FACE_RANKS = frozenset({CardRank.QUEEN, CardRank.JACK, CardRank.KING})

_RANK_GLYPHS: dict[CardRank, Grid] = {
    CardRank.FOUR: ['x.x', 'x.x', 'xxx', '..x', '..x'],
    CardRank.FIVE: ['xxx', 'x..', 'xxx', '..x', 'xxx'],
    CardRank.SIX: ['xxx', 'x..', 'xxx', 'x.x', 'xxx'],
    CardRank.SEVEN: ['xxx', '..x', '..x', '.x.', '.x.'],
    CardRank.QUEEN: ['xxx', 'x.x', 'x.x', 'xxx', '.xx'],
    CardRank.JACK: ['..x', '..x', '..x', 'x.x', 'xxx'],
    CardRank.KING: ['x.x', 'xx.', 'x..', 'xx.', 'x.x'],
    CardRank.ACE: ['.x.', 'x.x', 'xxx', 'x.x', 'x.x'],
    CardRank.TWO: ['xxx', '..x', 'xxx', 'x..', 'xxx'],
    CardRank.THREE: ['xxx', '..x', '.xx', '..x', 'xxx'],
}

_SMALL_SUITS: dict[CardSuit, Grid] = {
    CardSuit.HEARTS: ['.x.x.', 'xxxxx', 'xxxxx', '.xxx.', '..x..'],
    CardSuit.DIAMONDS: ['..x..', '.xxx.', 'xxxxx', '.xxx.', '..x..'],
    CardSuit.SPADES: ['..x..', '.xxx.', 'xxxxx', '..x..', '.xxx.'],
    CardSuit.CLUBS: ['.xxx.', '.xxx.', 'xxxxx', 'x.x.x', '.xxx.'],
}

_LARGE_SUITS: dict[CardSuit, Grid] = {
    CardSuit.HEARTS: [
        '.xx...xx.',
        'xxxx.xxxx',
        'xxxxxxxxx',
        'xxxxxxxxx',
        '.xxxxxxx.',
        '..xxxxx..',
        '...xxx...',
        '....x....',
        '.........',
    ],
    CardSuit.DIAMONDS: [
        '....x....',
        '...xxx...',
        '..xxxxx..',
        '.xxxxxxx.',
        'xxxxxxxxx',
        '.xxxxxxx.',
        '..xxxxx..',
        '...xxx...',
        '....x....',
    ],
    CardSuit.SPADES: [
        '....x....',
        '...xxx...',
        '..xxxxx..',
        '.xxxxxxx.',
        'xxxxxxxxx',
        'xxxxxxxxx',
        '.xx.x.xx.',
        '....x....',
        '...xxx...',
    ],
    CardSuit.CLUBS: [
        '...xxx...',
        '..xxxxx..',
        '...xxx...',
        '.xx.x.xx.',
        'xxxxxxxxx',
        'xxxxxxxxx',
        '.xx.x.xx.',
        '....x....',
        '...xxx...',
    ],
}

_MANILHA_STAR: Grid = ['..x..', 'xxxxx', '.xxx.', '.x.x.', 'x...x']

# Figuras em meio corpo (10x13), espelhadas de ponta-cabeça como no baralho tradicional.
# `x` é a cor do naipe; as outras letras são cores de `PALETTE`; `.` é o fundo da carta.
_FIGURES: dict[CardRank, Grid] = {
    CardRank.KING: [
        '.y..yy..y.',
        '.yyyyyyyy.',
        '.yxyyyyxy.',
        '..hhhhhh..',
        '.hssssssh.',
        '.hskssksh.',
        '.hssSSssh.',
        '.hhhhhhhh.',
        '.hhhkkhhh.',
        '..hhhhhh..',
        'xxWyyyyWxx',
        'xcxyWWyxcx',
        'xcxyxxyxcx',
    ],
    CardRank.QUEEN: [
        '...y..y...',
        '..yyyyyy..',
        '..yxyyxy..',
        '.hhhhhhhh.',
        'hhsssssshh',
        'hhsksskshh',
        'hhssSSsshh',
        'hhssrrsshh',
        'hh.ssss.hh',
        'hh.xWWx.hh',
        '.xxWyyWxx.',
        'xxcWyyWcxx',
        'xxxcyycxxx',
    ],
    CardRank.JACK: [
        '.....WWW..',
        '..xxxxxxW.',
        '.cccccccc.',
        '..hhhhhh..',
        '.hhsssshh.',
        '..skssks..',
        '..ssSSss..',
        '..sskkss..',
        '...ssss...',
        '..WWWWWW..',
        '.xWyxxyWx.',
        'xxyxccxyxx',
        'xxxyccyxxx',
    ],
}


def suit_color(suit: CardSuit) -> ColorRGB:
    """Retorna a cor do naipe: vermelho para Ouros/Copas, preto para Espadas/Paus.

    Args:
        suit: Naipe da carta.

    Returns:
        Cor RGB do naipe.
    """
    return PALETTE['r'] if suit in RED_SUITS else PALETTE['n']


def _stamp(
    surface: pygame.Surface,
    glyph: Grid,
    x: int,
    y: int,
    color: ColorRGB,
    flip: bool = False,
) -> None:
    """Pinta os pixels `x` de `glyph` em `surface`, opcionalmente girado 180°."""
    rows = [row[::-1] for row in reversed(glyph)] if flip else glyph
    for dy, row in enumerate(rows):
        for dx, char in enumerate(row):
            if char == 'x':
                surface.set_at((x + dx, y + dy), color)


def _paint_figure(surface: pygame.Surface, figure: Grid, x: int, y: int, color: ColorRGB) -> None:
    """Pinta a figura e sua cópia girada 180° logo abaixo (carta de duas cabeças)."""
    flipped = [row[::-1] for row in reversed(figure)]
    for dy, row in enumerate([*figure, *flipped]):
        for dx, char in enumerate(row):
            if char == '.':
                continue
            surface.set_at((x + dx, y + dy), color if char == 'x' else PALETTE[char])


def _blank_card(fill: ColorRGB, border: ColorRGB) -> pygame.Surface:
    """Cria a base 24x34 com borda e cantos arredondados em pixel."""
    width, height = CARD_GRID_SIZE
    card = pygame.Surface(CARD_GRID_SIZE, pygame.SRCALPHA)
    card.fill(fill)
    pygame.draw.rect(card, border, card.get_rect(), 1)
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        card.set_at(corner, (0, 0, 0, 0))
    return card


def render_card(card: Card) -> pygame.Surface:
    """Desenha a frente de uma carta em 96x136.

    Args:
        card: Carta a desenhar.

    Returns:
        Superfície da carta, sem destaque de manilha.
    """
    width, height = CARD_GRID_SIZE
    color = suit_color(card.suit)
    face = _blank_card(PALETTE['w'], PALETTE['k'])

    rank = _RANK_GLYPHS[card.rank]
    small = _SMALL_SUITS[card.suit]
    large = _LARGE_SUITS[card.suit]

    _stamp(face, rank, 2, 2, color)
    _stamp(face, small, 1, 8, color)
    _stamp(face, rank, width - 5, height - 7, color, flip=True)
    _stamp(face, small, width - 6, height - 13, color, flip=True)

    center_x = (width - 9) // 2
    center_y = (height - 9) // 2
    if card.rank in FACE_RANKS:
        frame = pygame.Rect(6, 3, 12, 28)
        pygame.draw.rect(face, PALETTE['y'], frame, 1)
        _paint_figure(face, _FIGURES[card.rank], frame.x + 1, frame.y + 1, color)
    else:
        _stamp(face, large, center_x, center_y, color)

    return pygame.transform.scale(face, CARD_SIZE)


def render_card_back() -> pygame.Surface:
    """Desenha o verso da carta (mãos rivais e Mão de Ferro) em 96x136.

    Returns:
        Superfície do verso: vinho com losangos e emblema dourado.
    """
    width, height = CARD_GRID_SIZE
    back = _blank_card(PALETTE['R'], PALETTE['k'])
    pygame.draw.rect(back, PALETTE['w'], pygame.Rect(2, 2, width - 4, height - 4), 1)
    for y in range(3, height - 3):
        for x in range(3, width - 3):
            if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                back.set_at((x, y), PALETTE['r'])
    _stamp(back, _LARGE_SUITS[CardSuit.DIAMONDS], (width - 9) // 2, (height - 9) // 2, PALETTE['y'])
    return pygame.transform.scale(back, CARD_SIZE)


def highlight_manilha(card_surface: pygame.Surface) -> pygame.Surface:
    """Devolve uma cópia da carta com borda dourada e estrela de manilha.

    Funciona com qualquer tamanho de carta (desenhada aqui ou carregada de `.png`).

    Args:
        card_surface: Frente da carta.

    Returns:
        Nova superfície com o destaque aplicado.
    """
    highlighted = card_surface.copy()
    rect = highlighted.get_rect()
    thickness = max(2, rect.width // 24)
    pygame.draw.rect(highlighted, PALETTE['y'], rect, thickness, border_radius=thickness)
    pygame.draw.rect(
        highlighted, PALETTE['Y'], rect.inflate(-2 * thickness, -2 * thickness), thickness // 2
    )

    pixel = max(1, rect.width // CARD_GRID_SIZE[0])
    star = pygame.Surface((5, 5), pygame.SRCALPHA)
    _stamp(star, _MANILHA_STAR, 0, 0, PALETTE['Y'])
    star = pygame.transform.scale(star, (5 * pixel, 5 * pixel))
    highlighted.blit(star, (rect.right - 7 * pixel, 2 * pixel))
    return highlighted
