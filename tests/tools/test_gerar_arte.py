import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import pygame

from tools.gerar_arte import all_assets, export


class GerarArteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_exports_every_asset_and_keeps_existing_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            saved, kept = export(root)
            self.assertEqual(len(saved), len(all_assets()))
            self.assertEqual(kept, [])
            self.assertTrue((root / 'cards' / 'back.png').is_file())
            self.assertTrue((root / 'portraits' / 'barto_preocupado.png').is_file())

            edited = root / 'sprites' / 'table.png'
            edited.write_bytes(b'editado a mao')
            saved, kept = export(root)
            self.assertEqual(saved, [])
            self.assertIn(edited, kept)
            self.assertEqual(edited.read_bytes(), b'editado a mao')

            export(root, overwrite=True)
            self.assertNotEqual(edited.read_bytes(), b'editado a mao')

    def test_exports_all_40_cards_plus_back(self):
        cards = [path for path in all_assets() if path.parts[0] == 'cards']
        self.assertEqual(len(cards), 41)
