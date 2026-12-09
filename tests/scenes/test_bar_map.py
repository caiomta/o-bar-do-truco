"""Testes unitários e de integração da cena do mapa do bar (Issue #9 / PR #34)."""

import math
import os
import unittest
from unittest.mock import patch

import pygame

from core.scene_manager import Scene, SceneContext, SceneManager, SceneState
from core.setting import (
    FPS,
    PLAYER_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TILE_SIZE,
)
from scenes.bar_map import (
    BAR_LAYOUT,
    INTERACTION_MARGIN,
    INTERACTION_TARGETS,
    TABLE_DIALOGUES,
    BarMapScene,
    Interactable,
    Obstacle,
    Player,
)
from scenes.dialogue import DialogueScene


class FakePressedKeys:
    """Simula o retorno de `pygame.key.get_pressed()` em testes."""

    def __init__(self, *pressed_keys: int) -> None:
        self._pressed = set(pressed_keys)

    def __getitem__(self, key: int) -> bool:
        return key in self._pressed


class RecordingScene(Scene):
    """Cena dublê compatível com `Scene` para validar transições do `SceneManager`."""

    def __init__(self, manager: SceneManager) -> None:
        super().__init__(manager)
        self.enter_calls: list[SceneContext] = []
        self.exit_count = 0
        self.handled_events: list[list[pygame.event.Event]] = []
        self.updated_dts: list[float] = []
        self.drawn_surfaces: list[pygame.Surface] = []

    def on_enter(self, context: SceneContext | None = None) -> None:
        self.enter_calls.append(context if context is not None else {})

    def on_exit(self) -> None:
        self.exit_count += 1

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        self.handled_events.append(events)

    def update(self, dt: float) -> None:
        self.updated_dts.append(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.drawn_surfaces.append(surface)


class BarMapSceneTests(unittest.TestCase):
    """Valida configurações, mapa, física, interações e integração com `SceneManager`."""

    @classmethod
    def setUpClass(cls) -> None:
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def _create_manager_with_bar(
        self,
        *,
        register_targets: bool = True,
        enter_bar: bool = True,
        context: SceneContext | None = None,
    ) -> tuple[SceneManager, BarMapScene | None]:
        manager = SceneManager()
        manager.register(SceneState.BAR_MAP, BarMapScene)
        if register_targets:
            manager.register(SceneState.TRUCO, RecordingScene)
            manager.register(SceneState.CUTSCENE, RecordingScene)

        if not enter_bar:
            return manager, None

        manager.change_scene(SceneState.BAR_MAP, context=context)
        scene = manager.current_scene
        assert isinstance(scene, BarMapScene)
        return manager, scene

    def _find_cells(self, symbol: str) -> list[tuple[int, int]]:
        coords: list[tuple[int, int]] = []
        for row_idx, row in enumerate(BAR_LAYOUT):
            for col_idx, cell in enumerate(row):
                if cell == symbol:
                    coords.append((col_idx, row_idx))
        return coords

    def _move_player(
        self,
        scene: BarMapScene,
        keys: list[int],
        dt: float = 0.016,
        steps: int = 1,
    ) -> None:
        pressed = FakePressedKeys(*keys)
        with patch('pygame.key.get_pressed', return_value=pressed):
            for _ in range(steps):
                scene.update(dt)

    def _place_player_adjacent_left(
        self,
        player: Player,
        target_rect: pygame.Rect,
        gap: int,
    ) -> None:
        player.rect.midright = (target_rect.left - gap, target_rect.centery)
        player.pos = pygame.math.Vector2(player.rect.topleft)

    def test_settings_and_layout_dimensions_fit_1280x720(self) -> None:
        self.assertEqual(SCREEN_WIDTH, 1280)
        self.assertEqual(SCREEN_HEIGHT, 720)
        self.assertEqual(TILE_SIZE, 64)
        self.assertEqual(FPS, 60)
        self.assertGreater(PLAYER_SPEED, 0)
        self.assertEqual(INTERACTION_MARGIN, 12)

        rows = len(BAR_LAYOUT)
        cols = len(BAR_LAYOUT[0])
        self.assertGreater(rows, 0)
        self.assertTrue(all(len(row) == cols for row in BAR_LAYOUT))
        self.assertEqual(cols * TILE_SIZE, SCREEN_WIDTH)
        self.assertLessEqual(rows * TILE_SIZE, SCREEN_HEIGHT)

        self.assertTrue(all(cell == 'W' for cell in BAR_LAYOUT[0]))
        self.assertTrue(all(cell == 'W' for cell in BAR_LAYOUT[-1]))
        self.assertTrue(all(row[0] == 'W' and row[-1] == 'W' for row in BAR_LAYOUT))

        self.assertGreater(len(self._find_cells('B')), 0)
        self.assertEqual(len(self._find_cells('1')), 1)
        self.assertEqual(len(self._find_cells('2')), 1)
        self.assertEqual(len(self._find_cells('3')), 1)
        self.assertEqual(len(self._find_cells('O')), 1)
        self.assertEqual(len(self._find_cells('N')), 1)
        self.assertEqual(len(self._find_cells('P')), 1)

    def test_bar_map_scene_inherits_from_scene_and_registers_lazily(self) -> None:
        self.assertTrue(issubclass(BarMapScene, Scene))
        with self.assertRaises(TypeError):
            BarMapScene()  # type: ignore[call-arg]

        manager, _ = self._create_manager_with_bar(enter_bar=False)
        self.assertIsNone(manager.current_state)
        self.assertIsNone(manager.current_scene)

        dados: SceneContext = {'spawn': 'porta', 'moedas': 1}
        manager.change_scene(SceneState.BAR_MAP, context=dados)
        dados['moedas'] = 99

        scene = manager.current_scene
        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertIsInstance(scene, BarMapScene)
        assert isinstance(scene, BarMapScene)
        self.assertIs(scene.manager, manager)
        self.assertEqual(scene.last_context, {'spawn': 'porta', 'moedas': 1})

    def test_scene_builds_player_walls_and_interactables(self) -> None:
        _, scene = self._create_manager_with_bar()
        assert scene is not None
        self.assertIsInstance(scene.player, Player)
        assert scene.player is not None

        spawn_col, spawn_row = self._find_cells('P')[0]
        expected_center = (
            spawn_col * TILE_SIZE + TILE_SIZE // 2,
            spawn_row * TILE_SIZE + TILE_SIZE // 2,
        )
        self.assertEqual(scene.player.rect.center, expected_center)
        self.assertIn(scene.player, scene.all_sprites)

        expected_events = set(INTERACTION_TARGETS.keys())
        actual_events = {obj.event_id for obj in scene.interactables}
        self.assertEqual(actual_events, expected_events)

        for obj in scene.interactables:
            self.assertIsInstance(obj, Interactable)
            self.assertIsInstance(obj, Obstacle)
            self.assertEqual(obj.target_state, INTERACTION_TARGETS[obj.event_id])
            self.assertIn(obj, scene.walls)
            self.assertIn(obj, scene.all_sprites)

        expected_wall_count = sum(
            cell in {'W', 'B', '1', '2', '3', 'O', 'N'} for row in BAR_LAYOUT for cell in row
        )
        self.assertEqual(len(scene.walls), expected_wall_count)

    def test_player_stands_still_without_input_or_non_positive_dt(self) -> None:
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None
        initial_pos = scene.player.pos.copy()
        initial_rect = scene.player.rect.copy()

        self._move_player(scene, [], dt=0.05)
        self.assertEqual(scene.player.pos, initial_pos)
        self.assertEqual(scene.player.rect, initial_rect)

        for dt in (0.0, -0.05):
            with self.subTest(dt=dt):
                pressed = FakePressedKeys(pygame.K_d, pygame.K_s)
                with patch('pygame.key.get_pressed', return_value=pressed):
                    manager.update(dt)
                self.assertEqual(scene.player.pos, initial_pos)
                self.assertEqual(scene.player.rect, initial_rect)

    def test_player_cardinal_movement_wasd_and_arrows(self) -> None:
        cases = [
            (pygame.K_w, (0, -1)),
            (pygame.K_UP, (0, -1)),
            (pygame.K_s, (0, 1)),
            (pygame.K_DOWN, (0, 1)),
            (pygame.K_a, (-1, 0)),
            (pygame.K_LEFT, (-1, 0)),
            (pygame.K_d, (1, 0)),
            (pygame.K_RIGHT, (1, 0)),
        ]
        dt = 0.05
        expected_delta = PLAYER_SPEED * dt

        for key, (dx_sign, dy_sign) in cases:
            with self.subTest(key=key):
                _, scene = self._create_manager_with_bar()
                assert scene is not None and scene.player is not None
                start_x, start_y = scene.player.pos.x, scene.player.pos.y

                self._move_player(scene, [key], dt=dt)

                self.assertAlmostEqual(
                    scene.player.pos.x - start_x,
                    dx_sign * expected_delta,
                    places=4,
                )
                self.assertAlmostEqual(
                    scene.player.pos.y - start_y,
                    dy_sign * expected_delta,
                    places=4,
                )

    def test_opposite_keys_cancel_movement(self) -> None:
        _, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None
        start = scene.player.pos.copy()

        self._move_player(
            scene,
            [pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s],
            dt=0.05,
        )

        self.assertEqual(scene.player.pos, start)

    def test_diagonal_movement_is_normalized_and_scales_with_dt(self) -> None:
        for dt, keys in (
            (0.05, [pygame.K_w, pygame.K_d]),
            (0.10, [pygame.K_DOWN, pygame.K_LEFT]),
        ):
            with self.subTest(dt=dt, keys=keys):
                _, scene = self._create_manager_with_bar()
                assert scene is not None and scene.player is not None
                start = scene.player.pos.copy()

                self._move_player(scene, keys, dt=dt)

                displacement = scene.player.pos - start
                expected_distance = PLAYER_SPEED * dt
                self.assertAlmostEqual(displacement.length(), expected_distance, places=3)
                expected_component = expected_distance / math.sqrt(2)
                self.assertAlmostEqual(abs(displacement.x), expected_component, places=3)
                self.assertAlmostEqual(abs(displacement.y), expected_component, places=3)

    def test_collision_stops_player_flush_in_all_four_directions(self) -> None:
        obstacle = Obstacle(300, 300, TILE_SIZE, TILE_SIZE, (255, 0, 0))
        walls = pygame.sprite.Group(obstacle)

        directions = [
            (
                'right',
                pygame.K_d,
                (236, 308),
                lambda p: self.assertEqual(p.rect.right, obstacle.rect.left),
            ),
            (
                'left',
                pygame.K_a,
                (380, 308),
                lambda p: self.assertEqual(p.rect.left, obstacle.rect.right),
            ),
            (
                'down',
                pygame.K_s,
                (308, 236),
                lambda p: self.assertEqual(p.rect.bottom, obstacle.rect.top),
            ),
            (
                'up',
                pygame.K_w,
                (308, 380),
                lambda p: self.assertEqual(p.rect.top, obstacle.rect.bottom),
            ),
        ]

        for name, key, start_topleft, check_edge in directions:
            with self.subTest(direction=name):
                player = Player(0, 0)
                player.rect.topleft = start_topleft
                player.pos = pygame.math.Vector2(start_topleft)
                pressed = FakePressedKeys(key)

                with patch('pygame.key.get_pressed', return_value=pressed):
                    for _ in range(20):
                        player.update(0.02, walls)

                self.assertFalse(player.rect.colliderect(obstacle.rect))
                check_edge(player)

    def test_player_cannot_cross_any_outer_wall(self) -> None:
        rows = len(BAR_LAYOUT)
        cols = len(BAR_LAYOUT[0])
        min_x = TILE_SIZE
        max_x = (cols - 1) * TILE_SIZE
        min_y = TILE_SIZE
        max_y = (rows - 1) * TILE_SIZE

        for key in (pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d):
            with self.subTest(key=key):
                _, scene = self._create_manager_with_bar()
                assert scene is not None and scene.player is not None
                self._move_player(scene, [key], dt=0.05, steps=80)

                self.assertGreaterEqual(scene.player.rect.left, min_x)
                self.assertLessEqual(scene.player.rect.right, max_x)
                self.assertGreaterEqual(scene.player.rect.top, min_y)
                self.assertLessEqual(scene.player.rect.bottom, max_y)

    def test_player_collides_with_counter_tables_boss_and_npc(self) -> None:
        _, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        counter_col, counter_row = self._find_cells('B')[0]
        counter_rect = pygame.Rect(
            counter_col * TILE_SIZE,
            counter_row * TILE_SIZE,
            TILE_SIZE,
            TILE_SIZE,
        )
        targets: list[tuple[str, pygame.Rect]] = [('balcao', counter_rect)]
        targets.extend((obj.event_id, obj.rect) for obj in scene.interactables)

        for label, target_rect in targets:
            with self.subTest(target=label):
                self._place_player_adjacent_left(scene.player, target_rect, gap=10)
                self._move_player(scene, [pygame.K_d], dt=0.05, steps=10)

                self.assertFalse(scene.player.rect.colliderect(target_rect))
                self.assertEqual(scene.player.rect.right, target_rect.left)

    def test_diagonal_collision_slides_along_free_axis(self) -> None:
        wall = Obstacle(300, 200, TILE_SIZE, TILE_SIZE * 4, (255, 0, 0))
        walls = pygame.sprite.Group(wall)
        player = Player(0, 0)
        player.rect.topleft = (244, 300)
        player.pos = pygame.math.Vector2(player.rect.topleft)

        pressed = FakePressedKeys(pygame.K_d, pygame.K_s)
        with patch('pygame.key.get_pressed', return_value=pressed):
            for _ in range(10):
                player.update(0.02, walls)

        self.assertEqual(player.rect.right, wall.rect.left)
        self.assertGreater(player.rect.top, 300)
        self.assertFalse(player.rect.colliderect(wall.rect))

    def test_interaction_does_nothing_when_far_or_with_other_keys(self) -> None:
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        e_event = pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})
        manager.handle_events([e_event])
        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertIsNone(manager.previous_state)

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_1')
        self._place_player_adjacent_left(scene.player, mesa.rect, gap=4)

        other_events = [
            pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_SPACE}),
            pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_RETURN}),
        ]
        manager.handle_events(other_events)
        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertIsNone(manager.previous_state)

    def test_interaction_transitions_to_expected_scene_and_context(self) -> None:
        expected_targets = {
            'mesa_1': SceneState.TRUCO,
            'mesa_2': SceneState.TRUCO,
            'mesa_3': SceneState.TRUCO,
            'boss_ovudo': SceneState.TRUCO,
            'npc_bebado': SceneState.CUTSCENE,
        }
        e_event = pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})

        for event_id, target_state in expected_targets.items():
            with self.subTest(event_id=event_id, target_state=target_state):
                manager, scene = self._create_manager_with_bar()
                assert scene is not None and scene.player is not None

                obj = next(item for item in scene.interactables if item.event_id == event_id)
                self._place_player_adjacent_left(scene.player, obj.rect, gap=4)

                manager.handle_events([e_event])

                expected_context = {'event_id': event_id, 'source': SceneState.BAR_MAP.value}
                dialogue_id = TABLE_DIALOGUES.get(event_id)
                if dialogue_id is not None:
                    # mesas abrem o diálogo de apresentação, que depois segue para o truco
                    expected_state = SceneState.CUTSCENE
                    expected_context = {
                        'dialogue_id': dialogue_id,
                        'next_state': target_state,
                        'next_context': expected_context,
                    }
                else:
                    expected_state = target_state

                self.assertEqual(manager.current_state, expected_state)
                self.assertEqual(manager.previous_state, SceneState.BAR_MAP)
                target_scene = manager.current_scene
                self.assertIsInstance(target_scene, RecordingScene)
                assert isinstance(target_scene, RecordingScene)
                self.assertEqual(target_scene.enter_calls[-1], expected_context)

    def test_returning_via_go_back_reuses_cached_bar_and_preserves_position(self) -> None:
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_1')
        self._place_player_adjacent_left(scene.player, mesa.rect, gap=4)
        saved_topleft = scene.player.rect.topleft

        manager.handle_events([pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})])
        self.assertEqual(manager.current_state, SceneState.CUTSCENE)

        manager.go_back({'resultado': 'vitoria'})

        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertEqual(manager.previous_state, SceneState.CUTSCENE)
        self.assertIs(manager.current_scene, scene)
        self.assertEqual(scene.player.rect.topleft, saved_topleft)
        self.assertEqual(scene.last_context, {'resultado': 'vitoria'})

    def test_interaction_with_unregistered_target_raises_without_corrupting_state(self) -> None:
        manager, scene = self._create_manager_with_bar(register_targets=False)
        assert scene is not None and scene.player is not None

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_1')
        self._place_player_adjacent_left(scene.player, mesa.rect, gap=4)

        with self.assertRaises(ValueError):
            manager.handle_events([pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})])

        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertIs(manager.current_scene, scene)
        self.assertIsNone(manager.previous_state)

    def test_interaction_zone_boundary_uses_12px_margin(self) -> None:
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_2')
        e_event = pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})

        self._place_player_adjacent_left(scene.player, mesa.rect, gap=INTERACTION_MARGIN)
        manager.handle_events([e_event])
        self.assertEqual(manager.current_state, SceneState.BAR_MAP)

        self._place_player_adjacent_left(scene.player, mesa.rect, gap=INTERACTION_MARGIN - 1)
        manager.handle_events([e_event])
        self.assertEqual(manager.current_state, SceneState.CUTSCENE)
        target_scene = manager.current_scene
        assert isinstance(target_scene, RecordingScene)
        self.assertEqual(
            target_scene.enter_calls[-1]['next_context'],
            {'event_id': 'mesa_2', 'source': SceneState.BAR_MAP.value},
        )

    def test_closest_interactable_is_selected_when_multiple_are_in_range(self) -> None:
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        # Cria dois interativos próximos na mesma região para validar desempate por distância.
        scene.interactables.empty()
        far_obj = Interactable(400, 300, 32, 32, (255, 0, 0), 'mesa_1', SceneState.TRUCO)
        near_obj = Interactable(370, 300, 32, 32, (0, 255, 0), 'npc_bebado', SceneState.CUTSCENE)
        scene.interactables.add(far_obj, near_obj)

        scene.player.rect.topleft = (340, 292)
        scene.player.pos = pygame.math.Vector2(scene.player.rect.topleft)

        manager.handle_events([pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})])

        self.assertEqual(manager.current_state, SceneState.CUTSCENE)
        target_scene = manager.current_scene
        assert isinstance(target_scene, RecordingScene)
        self.assertEqual(
            target_scene.enter_calls[-1],
            {'event_id': 'npc_bebado', 'source': SceneState.BAR_MAP.value},
        )

    def test_table_dialogue_leads_to_truco_with_table_context(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.BAR_MAP, BarMapScene)
        manager.register(SceneState.CUTSCENE, DialogueScene)
        manager.register(SceneState.TRUCO, RecordingScene)
        manager.change_scene(SceneState.BAR_MAP)
        scene = manager.current_scene
        assert isinstance(scene, BarMapScene) and scene.player is not None

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_3')
        self._place_player_adjacent_left(scene.player, mesa.rect, gap=4)
        manager.handle_events([pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_e})])

        dialogue = manager.current_scene
        assert isinstance(dialogue, DialogueScene) and dialogue.script is not None
        self.assertEqual(dialogue.script.dialogue_id, 'mesa_3')

        for _ in dialogue.script.lines:
            dialogue.advance()

        self.assertEqual(manager.current_state, SceneState.TRUCO)
        truco = manager.current_scene
        assert isinstance(truco, RecordingScene)
        self.assertEqual(
            truco.enter_calls[-1], {'event_id': 'mesa_3', 'source': SceneState.BAR_MAP.value}
        )

    def test_draw_renders_far_and_near_interactable_without_errors(self) -> None:
        screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        manager, scene = self._create_manager_with_bar()
        assert scene is not None and scene.player is not None

        manager.draw(screen)

        mesa = next(obj for obj in scene.interactables if obj.event_id == 'mesa_1')
        self._place_player_adjacent_left(scene.player, mesa.rect, gap=4)
        manager.draw(screen)


if __name__ == '__main__':
    unittest.main()
