"""Carregamento e cache de imagens com *fallback* seguro.

Ordem de busca de cada imagem:
1. Arquivo `.png` em `assets/<categoria>/<nome>.png` (arte feita à mão tem prioridade);
2. Pixel art desenhada em código (`ui.pixel_art` e `ui.card_art`);
3. Quadriculado magenta "imagem faltando", para o jogo nunca quebrar.

Exemplo:

.. code-block:: python

    assets = AssetLoader()
    mesa = assets.sprite('table')
    retrato = assets.portrait('garto', 'preocupado')
    carta = assets.card(Card(CardRank.SEVEN, CardSuit.HEARTS), manilha=True)
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pygame

from core.truco.cards import Card, CardRank, CardSuit
from ui import card_art, pixel_art

ASSETS_DIR: Path = Path(__file__).resolve().parent.parent / 'assets'

CARDS = 'cards'
SPRITES = 'sprites'
PORTRAITS = 'portraits'
ITEMS = 'items'
CATEGORIES = (CARDS, SPRITES, PORTRAITS, ITEMS)

CARD_BACK_NAME = 'back'

type Size = tuple[int, int]
type ProceduralFactory = Callable[[str], pygame.Surface | None]


def card_file_name(card: Card) -> str:
    """Nome do arquivo (sem `.png`) da frente de uma carta, ex.: `'7_hearts'`.

    Args:
        card: Carta desejada.

    Returns:
        Nome no formato `<valor>_<naipe>`.
    """
    return f'{card.rank.value}_{card.suit.value}'


def missing_surface(size: Size = (64, 64)) -> pygame.Surface:
    """Cria o quadriculado magenta/preto usado quando nenhuma imagem é encontrada.

    Args:
        size: Tamanho da superfície.

    Returns:
        Superfície opaca bem visível, para o problema ser notado sem travar o jogo.
    """
    surface = pygame.Surface(size)
    surface.fill((255, 0, 255))
    square = max(1, min(size) // 4)
    for y in range(0, size[1], square):
        for x in range(0, size[0], square):
            if (x // square + y // square) % 2:
                surface.fill((0, 0, 0), pygame.Rect(x, y, square, square))
    return surface


def _procedural_card(name: str) -> pygame.Surface | None:
    """Desenha a carta `<valor>_<naipe>` ou o verso (`back`)."""
    if name == CARD_BACK_NAME:
        return card_art.render_card_back()
    rank, _, suit = name.partition('_')
    try:
        card = Card(CardRank(rank), CardSuit(suit))
    except ValueError:
        return None
    return card_art.render_card(card)


def _procedural_portrait(name: str) -> pygame.Surface | None:
    """Desenha `<retrato>` ou `<retrato>_<expressao>`.

    O nome do retrato pode ter `_` (ex.: `ze_vinicius`), então a expressão é o último trecho.
    """
    if name in pixel_art.PORTRAITS:
        return pixel_art.portrait(name)
    base, _, expression = name.rpartition('_')
    if expression not in pixel_art.PORTRAIT_EXPRESSIONS.get(base, {}):
        return None
    return pixel_art.portrait(base, expression)


_PROCEDURAL: dict[str, ProceduralFactory] = {
    CARDS: _procedural_card,
    SPRITES: pixel_art.sprite,
    PORTRAITS: _procedural_portrait,
    ITEMS: pixel_art.icon,
}


class AssetLoader:
    """Carrega imagens de `assets/` com cache e nunca levanta `FileNotFoundError`."""

    def __init__(self, root: Path = ASSETS_DIR) -> None:
        """Prepara o cache vazio.

        Args:
            root: Pasta raiz dos assets; útil para testes.
        """
        self.root = root
        self._cache: dict[tuple[str, str, Size | None], pygame.Surface] = {}
        self._available: dict[tuple[str, str], bool] = {}

    def image(self, category: str, name: str, size: Size | None = None) -> pygame.Surface:
        """Retorna a imagem `<categoria>/<nome>`, do disco, do código ou de emergência.

        Args:
            category: Uma de `CATEGORIES` (`'cards'`, `'sprites'`, `'portraits'`, `'items'`).
            name: Nome do arquivo sem `.png`.
            size: Tamanho final; `None` mantém o tamanho original.

        Returns:
            Superfície pronta para desenhar. A mesma instância é reaproveitada do cache.
        """
        key = (category, name, size)
        if key not in self._cache:
            surface = self._from_file(category, name)
            if surface is None:
                factory = _PROCEDURAL.get(category)
                surface = factory(name) if factory is not None else None
            if surface is None:
                surface = missing_surface(size or (64, 64))
            if size is not None and surface.get_size() != size:
                surface = pygame.transform.scale(surface, size)
            self._cache[key] = surface
        return self._cache[key]

    def has_image(self, category: str, name: str) -> bool:
        """Indica se há arte (arquivo ou desenho em código) para `<categoria>/<nome>`.

        Args:
            category: Categoria do asset.
            name: Nome do arquivo sem `.png`.

        Returns:
            `False` quando só restaria o quadriculado de emergência.
        """
        key = (category, name)
        if key not in self._available:
            factory = _PROCEDURAL.get(category)
            self._available[key] = (self.root / category / f'{name}.png').is_file() or (
                factory is not None and factory(name) is not None
            )
        return self._available[key]

    def sprite(self, name: str, size: Size | None = None) -> pygame.Surface:
        """Tile ou personagem do mapa (ex.: `'floor'`, `'table'`, `'garto'`).

        Args:
            name: Nome do sprite.
            size: Tamanho final; o padrão é 64x64.

        Returns:
            Superfície do sprite.
        """
        return self.image(SPRITES, name, size)

    def portrait(
        self, name: str, expression: str | None = None, size: Size | None = None
    ) -> pygame.Surface:
        """Retrato de personagem, tentando primeiro a versão com expressão.

        Args:
            name: Nome do retrato (campo `retrato` do diálogo).
            expression: Expressão (campo `expressao` do diálogo).
            size: Tamanho final; o padrão é 180x180.

        Returns:
            Superfície do retrato.
        """
        if expression is not None:
            with_expression = f'{name}_{expression}'
            if self.has_image(PORTRAITS, with_expression):
                return self.image(PORTRAITS, with_expression, size)
        return self.image(PORTRAITS, name, size)

    def item_icon(self, item_id: str, size: Size | None = None) -> pygame.Surface:
        """Ícone de coletável ou moeda (ex.: `'xray_glasses'`, `'coin_bronze'`).

        Args:
            item_id: Identificador do item (`Item.id`).
            size: Tamanho final; o padrão é 64x64.

        Returns:
            Superfície do ícone.
        """
        return self.image(ITEMS, item_id, size)

    def card(self, card: Card, manilha: bool = False, size: Size | None = None) -> pygame.Surface:
        """Frente de uma carta, com destaque dourado se for manilha.

        Args:
            card: Carta desejada.
            manilha: Se `True`, aplica borda e estrela de manilha.
            size: Tamanho final; o padrão é 96x136.

        Returns:
            Superfície da carta.
        """
        face = self.image(CARDS, card_file_name(card), size)
        if not manilha:
            return face
        key = (CARDS, f'{card_file_name(card)}#manilha', size)
        if key not in self._cache:
            self._cache[key] = card_art.highlight_manilha(face)
        return self._cache[key]

    def card_back(self, size: Size | None = None) -> pygame.Surface:
        """Verso da carta, usado nas mãos rivais e na Mão de Ferro.

        Args:
            size: Tamanho final; o padrão é 96x136.

        Returns:
            Superfície do verso.
        """
        return self.image(CARDS, CARD_BACK_NAME, size)

    def _from_file(self, category: str, name: str) -> pygame.Surface | None:
        """Lê `<root>/<categoria>/<nome>.png`, ou `None` se faltar ou estiver corrompido."""
        path = self.root / category / f'{name}.png'
        if not path.is_file():
            return None
        try:
            surface = pygame.image.load(path)
        except pygame.error:
            return None
        if pygame.display.get_surface() is not None:
            surface = surface.convert_alpha()
        return surface
