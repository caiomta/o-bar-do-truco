import json
import tempfile
import unittest
from pathlib import Path

from core.scene_manager import SceneState
from data.dialogues.dialogue_loader import (
    DIALOGUES_DIR,
    DialogueFormatError,
    list_dialogues,
    load_dialogue,
    parse_dialogue,
)

VALID = {
    'id_cena': 'teste',
    'proxima_cena': 'bar_map',
    'falas': [
        {'personagem': 'Bartô', 'texto': 'Truco!', 'retrato': 'barto', 'expressao': None},
        {'personagem': 'Sr. Ovudo Dumpty', 'texto': 'Seis!'},
    ],
}


class ParseDialogueTests(unittest.TestCase):
    def test_parses_valid_script(self):
        script = parse_dialogue(VALID)
        self.assertEqual(script.dialogue_id, 'teste')
        self.assertEqual(script.next_scene, 'bar_map')
        self.assertEqual(len(script.lines), 2)
        self.assertEqual(script.lines[0].portrait, 'barto')
        self.assertIsNone(script.lines[1].expression)

    def test_accepts_legacy_proxima_acao_and_missing_destination(self):
        data = {k: v for k, v in VALID.items() if k != 'proxima_cena'}
        self.assertIsNone(parse_dialogue(data).next_scene)
        self.assertEqual(parse_dialogue({**data, 'proxima_acao': 'truco'}).next_scene, 'truco')

    def test_rejects_invalid_shapes(self):
        cases = {
            'not object': [],
            'missing id': {'falas': VALID['falas']},
            'empty lines': {**VALID, 'falas': []},
            'line not object': {**VALID, 'falas': ['oi']},
            'missing speaker': {**VALID, 'falas': [{'texto': 'oi'}]},
            'blank text': {**VALID, 'falas': [{'personagem': 'Bartô', 'texto': '  '}]},
            'portrait wrong type': {
                **VALID,
                'falas': [{'personagem': 'Bartô', 'texto': 'oi', 'retrato': 3}],
            },
        }
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(DialogueFormatError):
                parse_dialogue(data)

    def test_error_message_points_to_line_number(self):
        data = {**VALID, 'falas': [VALID['falas'][0], {'personagem': 'Bartô'}]}
        with self.assertRaisesRegex(DialogueFormatError, 'fala 2.*texto'):
            parse_dialogue(data, source='x.json')


class LoadDialogueTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name: str, content: str) -> None:
        (self.folder / name).write_text(content, encoding='utf-8')

    def test_loads_from_folder(self):
        self._write('teste.json', json.dumps(VALID))
        self.assertEqual(load_dialogue('teste', self.folder).lines[1].text, 'Seis!')
        self.assertEqual(list_dialogues(self.folder), ['teste'])

    def test_rejects_comments_in_json(self):
        self._write('teste.json', '# comentario\n' + json.dumps(VALID))
        with self.assertRaisesRegex(DialogueFormatError, 'comentários'):
            load_dialogue('teste', self.folder)

    def test_id_must_match_filename(self):
        self._write('outro.json', json.dumps(VALID))
        with self.assertRaisesRegex(DialogueFormatError, 'nome do arquivo'):
            load_dialogue('outro', self.folder)

    def test_missing_file_and_unsafe_id(self):
        with self.assertRaises(FileNotFoundError):
            load_dialogue('nao_existe', self.folder)
        for bad_id in ('../segredo', 'Mesa 1', ''):
            with self.subTest(bad_id), self.assertRaises(DialogueFormatError):
                load_dialogue(bad_id, self.folder)


class ProjectDialoguesTests(unittest.TestCase):
    """Garante que todo roteiro versionado em data/dialogues/ é válido."""

    def test_folder_resolves_to_data_dialogues(self):
        self.assertEqual(DIALOGUES_DIR.parts[-2:], ('data', 'dialogues'))

    def test_all_project_dialogues_are_valid(self):
        ids = list_dialogues()
        self.assertIn('introducao', ids)
        valid_states = {state.value for state in SceneState}
        for dialogue_id in ids:
            with self.subTest(dialogue_id):
                script = load_dialogue(dialogue_id)
                if script.next_scene is not None:
                    self.assertIn(script.next_scene, valid_states)
