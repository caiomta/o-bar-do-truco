import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')

import pygame

from core.scene_manager import Scene, SceneContext, SceneManager, SceneState
from data.dialogues.dialogue_loader import DialogueLine, DialogueScript
from scenes.dialogue import (
    DialogueLayout,
    DialogueScene,
    speaker_color,
    speaker_initials,
    wrap_text,
)

LAYOUT = DialogueLayout.for_size(1280, 720)


class RecorderScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        super().__init__(manager)
        self.contexts: list[SceneContext] = []

    def on_enter(self, context: SceneContext | None = None) -> None:
        self.contexts.append(context or {})

    def on_exit(self) -> None:
        pass

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k)


def click(button: int = 1, pos: tuple[int, int] = (640, 600)) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


class DialogueSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.manager = SceneManager()
        self.manager.register(SceneState.CUTSCENE, DialogueScene)
        self.manager.register(SceneState.BAR_MAP, RecorderScene)
        self.manager.register(SceneState.TRUCO, RecorderScene)

    def start(self, **context: object) -> DialogueScene:
        self.manager.change_scene(SceneState.CUTSCENE, {'dialogue_id': 'introducao', **context})
        scene = self.manager.current_scene
        assert isinstance(scene, DialogueScene)
        return scene

    def finish(self, scene: DialogueScene) -> None:
        assert scene.script is not None
        for _ in scene.script.lines:
            scene.handle_events([key(pygame.K_SPACE)])

    def test_advances_with_space_enter_and_left_click_only(self):
        scene = self.start()
        scene.handle_events([key(pygame.K_a), click(button=3)])
        self.assertEqual(scene.index, 0)
        scene.handle_events([key(pygame.K_SPACE)])
        scene.handle_events([key(pygame.K_RETURN)])
        scene.handle_events([click()])
        self.assertEqual(scene.index, 3)

    def test_uses_json_destination_by_default(self):
        scene = self.start()
        self.finish(scene)
        self.assertTrue(scene.finished)
        self.assertEqual(self.manager.current_state, SceneState.BAR_MAP)

    def test_context_destination_has_priority_and_receives_next_context(self):
        scene = self.start(next_state=SceneState.TRUCO, next_context={'table_id': 'mesa_1'})
        self.finish(scene)
        self.assertEqual(self.manager.current_state, SceneState.TRUCO)
        truco = self.manager.current_scene
        assert isinstance(truco, RecorderScene)
        self.assertEqual(truco.contexts[-1], {'table_id': 'mesa_1'})

    def test_accepts_next_state_as_text(self):
        scene = self.start(next_state='truco')
        self.finish(scene)
        self.assertEqual(self.manager.current_state, SceneState.TRUCO)

    def test_extra_events_after_last_line_are_ignored(self):
        scene = self.start()
        assert scene.script is not None
        events = [key(pygame.K_SPACE)] * (len(scene.script.lines) + 5)
        scene.handle_events(events)
        self.assertEqual(self.manager.current_state, SceneState.BAR_MAP)

    def test_reentering_restarts_dialogue(self):
        scene = self.start()
        self.finish(scene)
        again = self.start()
        self.assertIs(again, scene)
        self.assertFalse(again.finished)
        self.assertEqual(again.index, 0)

    def test_invalid_context_raises_clear_errors(self):
        with self.assertRaisesRegex(ValueError, 'dialogue_id'):
            self.manager.change_scene(SceneState.CUTSCENE, {})
        with self.assertRaisesRegex(ValueError, 'desconhecida'):
            self.start(next_state='cozinha')

    def test_draw_renders_without_error_at_1280x720(self):
        scene = self.start()
        surface = pygame.Surface((1280, 720))
        scene.draw(surface)
        self.finish(scene)
        scene.draw(surface)

    def test_wrap_text_respects_width(self):
        font = pygame.font.Font(None, 32)
        text = 'Cinco mil reais no caderno e nenhuma carta boa na mão ' * 4
        lines = wrap_text(text, font, 300)
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(font.size(line)[0] <= 300 for line in lines))
        self.assertEqual(' '.join(lines), ' '.join(text.split()))

    def test_escape_skips_to_destination_with_context(self):
        scene = self.start(next_state=SceneState.TRUCO, next_context={'table_id': 'mesa_2'})
        scene.handle_events([key(pygame.K_ESCAPE)])
        self.assertTrue(scene.finished)
        self.assertEqual(self.manager.current_state, SceneState.TRUCO)
        truco = self.manager.current_scene
        assert isinstance(truco, RecorderScene)
        self.assertEqual(truco.contexts[-1], {'table_id': 'mesa_2'})

    def test_skip_button_click_skips_dialogue(self):
        scene = self.start()
        scene.handle_events([click(pos=LAYOUT.skip_button.center)])
        self.assertTrue(scene.finished)
        self.assertEqual(self.manager.current_state, SceneState.BAR_MAP)

    def test_advance_button_click_advances(self):
        scene = self.start()
        scene.handle_events([click(pos=LAYOUT.advance_button.center)])
        self.assertEqual(scene.index, 1)

    def test_click_outside_box_and_buttons_is_ignored(self):
        scene = self.start()
        scene.handle_events([click(pos=(640, 100))])
        self.assertEqual(scene.index, 0)
        self.assertFalse(scene.finished)

    def test_goes_back_when_no_destination_is_defined(self):
        script = DialogueScript('sem_destino', (DialogueLine('Bartô', 'Opa.'),))
        self.manager.change_scene(SceneState.BAR_MAP)
        with mock.patch('scenes.dialogue.load_dialogue', return_value=script):
            scene = self.start(next_context={'from': 'dialogo'})
        scene.handle_events([key(pygame.K_SPACE)])
        self.assertEqual(self.manager.current_state, SceneState.BAR_MAP)
        bar = self.manager.current_scene
        assert isinstance(bar, RecorderScene)
        self.assertEqual(bar.contexts[-1], {'from': 'dialogo'})

    def test_portrait_uses_expression_file_then_base_file_then_placeholder(self):
        scene = self.start()
        size = LAYOUT.portrait.size
        with tempfile.TemporaryDirectory() as folder:
            red = pygame.Surface((10, 10))
            red.fill((255, 0, 0))
            pygame.image.save(red, Path(folder) / 'barto_preocupado.png')
            blue = pygame.Surface((10, 10))
            blue.fill((0, 0, 255))
            pygame.image.save(blue, Path(folder) / 'barto.png')
            scene.portraits_dir = Path(folder)

            sad = scene._portrait_for(DialogueLine('Bartô', 'a', 'barto', 'preocupado'))
            happy = scene._portrait_for(DialogueLine('Bartô', 'a', 'barto', 'feliz'))
            missing = scene._portrait_for(DialogueLine('Ovudo', 'a', 'ovudo', 'serio'))

        self.assertEqual(sad.get_size(), size)
        self.assertEqual(sad.get_at((5, 5))[:3], (255, 0, 0))
        self.assertEqual(happy.get_at((5, 5))[:3], (0, 0, 255))
        self.assertEqual(missing.get_size(), size)
        self.assertEqual(missing.get_at((2, 2))[:3], speaker_color('Ovudo'))

    def test_speaker_helpers(self):
        self.assertEqual(speaker_color('Bartô'), speaker_color('Bartô'))
        self.assertNotEqual(speaker_color('Bartô'), speaker_color('Sr. Ovudo Dumpty'))
        self.assertEqual(speaker_initials('Sr. Ovudo Dumpty'), 'OD')
        self.assertEqual(speaker_initials('Bartô'), 'B')
