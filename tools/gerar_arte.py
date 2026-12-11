"""Exporta a pixel art desenhada em código para arquivos `.png` em `assets/`.

Uso, na raiz do projeto:

.. code-block:: bash

    python -m tools.gerar_arte            # cria só os arquivos que ainda não existem
    python -m tools.gerar_arte --sobrescrever  # recria todos

Por padrão, nenhum arquivo existente é sobrescrito, para não apagar arte
editada à mão. Depois de exportar, edite qualquer `.png` num editor de imagem:
o `AssetLoader` sempre dá prioridade ao arquivo.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pygame

from core.truco.cards import Card, CardRank, CardSuit
from ui import card_art, pixel_art
from ui.assets_loader import (
    ASSETS_DIR,
    CARD_BACK_NAME,
    CARDS,
    ITEMS,
    PORTRAITS,
    SPRITES,
    card_file_name,
)


def all_assets() -> dict[Path, pygame.Surface]:
    """Desenha todos os assets e devolve `caminho relativo -> superfície`.

    Returns:
        Dicionário com cartas, verso, sprites, retratos (com expressões) e ícones.
    """
    assets: dict[Path, pygame.Surface] = {}

    for suit in CardSuit:
        for rank in CardRank:
            card = Card(rank, suit)
            assets[Path(CARDS) / f'{card_file_name(card)}.png'] = card_art.render_card(card)
    assets[Path(CARDS) / f'{CARD_BACK_NAME}.png'] = card_art.render_card_back()

    for name in pixel_art.SPRITES:
        surface = pixel_art.sprite(name)
        if surface is not None:
            assets[Path(SPRITES) / f'{name}.png'] = surface

    for name in pixel_art.PORTRAITS:
        base = pixel_art.portrait(name)
        if base is not None:
            assets[Path(PORTRAITS) / f'{name}.png'] = base
        for expression in pixel_art.PORTRAIT_EXPRESSIONS.get(name, {}):
            surface = pixel_art.portrait(name, expression)
            if surface is not None:
                assets[Path(PORTRAITS) / f'{name}_{expression}.png'] = surface

    for name in pixel_art.ICONS:
        surface = pixel_art.icon(name)
        if surface is not None:
            assets[Path(ITEMS) / f'{name}.png'] = surface

    return assets


def export(root: Path = ASSETS_DIR, overwrite: bool = False) -> tuple[list[Path], list[Path]]:
    """Salva os assets em `root`, sem sobrescrever arquivos existentes por padrão.

    Args:
        root: Pasta `assets/` de destino.
        overwrite: Se `True`, recria também os arquivos que já existem.

    Returns:
        Listas `(salvos, mantidos)` com os caminhos completos.
    """
    saved: list[Path] = []
    kept: list[Path] = []
    for relative, surface in all_assets().items():
        path = root / relative
        if path.exists() and not overwrite:
            kept.append(path)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surface, path)
        saved.append(path)
    return saved, kept


def main() -> None:
    """Lê os argumentos da linha de comando e exporta os assets."""
    parser = argparse.ArgumentParser(description='Exporta a pixel art do jogo para assets/.')
    parser.add_argument(
        '--sobrescrever',
        action='store_true',
        help='recria também os arquivos que já existem (apaga edições feitas à mão)',
    )
    args = parser.parse_args()

    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    pygame.init()
    saved, kept = export(overwrite=args.sobrescrever)
    pygame.quit()

    print(f'{len(saved)} arquivo(s) salvo(s), {len(kept)} mantido(s) em {ASSETS_DIR}.')


if __name__ == '__main__':
    main()
