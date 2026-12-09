import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import pygame

from core.truco.cards import Card, CardRank, CardSuit
from data.items import create_placeholder_items
from ui import card_art, pixel_art
from ui.assets_loader import CATEGORIES, AssetLoader, card_file_name, missing_surface

MAGENTA = (255, 0, 255)


class AssetLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.assets = AssetLoader(self.root)

    def tearDown(self):
        self.folder.cleanup()

    def save_png(self, category: str, name: str, color: tuple[int, int, int]) -> None:
        image = pygame.Surface((8, 8))
        image.fill(color)
        (self.root / category).mkdir(exist_ok=True)
        pygame.image.save(image, self.root / category / f'{name}.png')

    def test_png_file_has_priority_over_pixel_art(self):
        self.save_png('sprites', 'table', (1, 2, 3))
        table = self.assets.sprite('table', (64, 64))
        self.assertEqual(table.get_size(), (64, 64))
        self.assertEqual(table.get_at((30, 30))[:3], (1, 2, 3))

    def test_falls_back_to_pixel_art_without_files(self):
        table = self.assets.sprite('table')
        self.assertEqual(table.get_size(), (64, 64))
        self.assertNotEqual(table.get_at((32, 32))[:3], MAGENTA)

    def test_unknown_asset_never_raises_and_uses_missing_surface(self):
        for category in (*CATEGORIES, 'categoria_que_nao_existe'):
            surface = self.assets.image(category, 'nao_existe', (40, 40))
            self.assertEqual(surface.get_size(), (40, 40))
            self.assertEqual(surface.get_at((0, 0))[:3], MAGENTA)

    def test_corrupted_png_falls_back_without_error(self):
        (self.root / 'sprites').mkdir()
        (self.root / 'sprites' / 'table.png').write_text('isto não é um png')
        table = self.assets.sprite('table')
        self.assertEqual(table.get_size(), (64, 64))

    def test_images_are_cached(self):
        self.assertIs(self.assets.sprite('floor'), self.assets.sprite('floor'))
        self.assertIsNot(self.assets.sprite('floor'), self.assets.sprite('floor', (32, 32)))

    def test_portrait_prefers_expression_then_base(self):
        self.save_png('portraits', 'barto', (9, 9, 9))
        self.save_png('portraits', 'barto_preocupado', (7, 7, 7))
        self.assertEqual(self.assets.portrait('barto', 'preocupado').get_at((1, 1))[:3], (7, 7, 7))
        self.assertEqual(self.assets.portrait('barto', 'inexistente').get_at((1, 1))[:3], (9, 9, 9))

    def test_portrait_expressions_from_pixel_art(self):
        base = self.assets.portrait('ovudo')
        happy = self.assets.portrait('ovudo', 'sorrindo')
        self.assertEqual(base.get_size(), (180, 180))
        self.assertNotEqual(pygame.image.tobytes(base, 'RGBA'), pygame.image.tobytes(happy, 'RGBA'))

    def test_every_card_and_back_has_art(self):
        for suit in CardSuit:
            for rank in CardRank:
                card = Card(rank, suit)
                self.assertTrue(self.assets.has_image('cards', card_file_name(card)), card)
                self.assertEqual(self.assets.card(card).get_size(), card_art.CARD_SIZE)
        self.assertEqual(self.assets.card_back().get_size(), card_art.CARD_SIZE)

    def test_manilha_is_highlighted_without_changing_normal_card(self):
        card = Card(CardRank.SEVEN, CardSuit.CLUBS)
        normal = self.assets.card(card)
        manilha = self.assets.card(card, manilha=True)
        self.assertIsNot(normal, manilha)
        self.assertEqual(manilha.get_at((1, 60))[:3], pixel_art.PALETTE['y'])
        self.assertNotEqual(normal.get_at((1, 60))[:3], pixel_art.PALETTE['y'])

    def test_every_item_and_coin_has_icon(self):
        ids = [item.id for item in create_placeholder_items()] + list(
            pixel_art.COIN_BY_TABLE.values()
        )
        for item_id in ids:
            self.assertTrue(self.assets.has_image('items', item_id), item_id)

    def test_every_dialogue_portrait_has_art(self):
        from data.dialogues.dialogue_loader import list_dialogues, load_dialogue

        for dialogue_id in list_dialogues():
            for line in load_dialogue(dialogue_id).lines:
                if line.portrait is not None:
                    self.assertTrue(self.assets.has_image('portraits', line.portrait))

    def test_portrait_name_with_underscore_is_not_read_as_expression(self):
        for name in ('ze_vinicius', 'seu_madrugada'):
            self.assertTrue(self.assets.has_image('portraits', name))
        self.assertFalse(self.assets.has_image('portraits', 'ze_vinicius_bravo'))
        self.assertTrue(self.assets.has_image('portraits', 'barto_preocupado'))

    def test_one_coin_per_table_with_different_metals(self):
        self.assertEqual(sorted(pixel_art.COIN_BY_TABLE), [1, 2, 3])
        coins = [self.assets.item_icon(name) for name in pixel_art.COIN_BY_TABLE.values()]
        faces = {coin.get_at((32, 12))[:3] for coin in coins}
        self.assertEqual(len(faces), 3)

    def test_missing_surface_size(self):
        self.assertEqual(missing_surface((10, 20)).get_size(), (10, 20))


class PixelArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_all_grids_are_valid(self):
        for name in pixel_art.SPRITES:
            self.assertEqual(pixel_art.sprite(name).get_size(), (64, 64), name)
        for name in pixel_art.ICONS:
            self.assertEqual(pixel_art.icon(name).get_size(), (64, 64), name)
        for name, expressions in pixel_art.PORTRAIT_EXPRESSIONS.items():
            for expression in (None, *expressions):
                self.assertEqual(pixel_art.portrait(name, expression).get_size(), (180, 180))

    def test_grid_errors_are_clear(self):
        with self.assertRaisesRegex(ValueError, 'mesmo tamanho'):
            pixel_art.grid_to_surface(['kk', 'k'])
        with self.assertRaisesRegex(ValueError, 'desconhecida'):
            pixel_art.grid_to_surface(['k?'])

    def test_transparent_pixels(self):
        surface = pixel_art.grid_to_surface(['.k'], scale=2)
        self.assertEqual(surface.get_at((0, 0)).a, 0)
        self.assertEqual(surface.get_at((3, 0))[:3], pixel_art.PALETTE['k'])

    def test_unknown_names_return_none(self):
        self.assertIsNone(pixel_art.sprite('nada'))
        self.assertIsNone(pixel_art.icon('nada'))
        self.assertIsNone(pixel_art.portrait('nada'))

    def test_suit_colors(self):
        self.assertEqual(card_art.suit_color(CardSuit.HEARTS), pixel_art.PALETTE['r'])
        self.assertEqual(card_art.suit_color(CardSuit.DIAMONDS), pixel_art.PALETTE['r'])
        self.assertEqual(card_art.suit_color(CardSuit.SPADES), pixel_art.PALETTE['n'])
        self.assertEqual(card_art.suit_color(CardSuit.CLUBS), pixel_art.PALETTE['n'])
