import unittest

import pygame

from core.scene_manager import Scene, SceneContext, SceneManager, SceneState


class FakeScene(Scene):
    def __init__(
        self,
        manager: SceneManager,
        name: str = 'fake',
        log: list[str] | None = None,
    ) -> None:
        super().__init__(manager)
        self.name = name
        self.log = log if log is not None else []
        self.enter_calls: list[SceneContext] = []
        self.exit_count = 0
        self.handled_events: list[list[pygame.event.Event]] = []
        self.updated_dts: list[float] = []
        self.drawn_surfaces: list[pygame.Surface] = []

    def on_enter(self, context: SceneContext | None = None) -> None:
        self.log.append(f'{self.name}.enter')
        self.enter_calls.append(context if context is not None else {})

    def on_exit(self) -> None:
        self.log.append(f'{self.name}.exit')
        self.exit_count += 1

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        self.handled_events.append(events)

    def update(self, dt: float) -> None:
        self.updated_dts.append(dt)

    def draw(self, surface: pygame.Surface) -> None:
        self.drawn_surfaces.append(surface)


class MinimalScene(Scene):
    def handle_events(self, events: list[pygame.event.Event]) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def on_enter(self, context: SceneContext | None = None) -> None:
        pass

    def on_exit(self) -> None:
        pass


class SceneManagerTests(unittest.TestCase):
    def test_scene_states_contains_expected_members(self) -> None:
        expected = {
            'MAIN_MENU',
            'BAR_MAP',
            'CUTSCENE',
            'TRUCO',
            'INVENTORY',
            'VICTORY',
            'DEFEAT',
        }
        self.assertEqual({state.name for state in SceneState}, expected)

    def test_scene_is_abstract_and_requires_loop_methods(self) -> None:
        manager = SceneManager()

        with self.assertRaises(TypeError):
            Scene(manager)  # type: ignore[abstract]

        class MissingDrawScene(Scene):
            def handle_events(self, events: list[pygame.event.Event]) -> None:
                pass

            def update(self, dt: float) -> None:
                pass

            def on_enter(self, context: SceneContext | None = None) -> None:
                pass

            def on_exit(self) -> None:
                pass

        with self.assertRaises(TypeError):
            MissingDrawScene(manager)  # type: ignore[abstract]

        class MissingLifecycleScene(Scene):
            def handle_events(self, events: list[pygame.event.Event]) -> None:
                pass

            def update(self, dt: float) -> None:
                pass

            def draw(self, surface: pygame.Surface) -> None:
                pass

        with self.assertRaises(TypeError):
            MissingLifecycleScene(manager)  # type: ignore[abstract]

        minimal = MinimalScene(manager)
        self.assertIs(minimal.manager, manager)
        minimal.on_enter({'key': 'value'})
        minimal.on_exit()

    def test_manager_starts_empty_and_delegates_safely_without_active_scene(self) -> None:
        manager = SceneManager()
        self.assertIsNone(manager.current_state)
        self.assertIsNone(manager.current_scene)
        self.assertIsNone(manager.previous_state)

        surface = pygame.Surface((10, 10))
        events = [pygame.event.Event(pygame.USEREVENT)]
        manager.handle_events(events)
        manager.update(0.016)
        manager.draw(surface)

    def test_register_is_lazy(self) -> None:
        manager = SceneManager()
        calls = 0

        def factory(mgr: SceneManager) -> Scene:
            nonlocal calls
            calls += 1
            return FakeScene(mgr, name='menu')

        manager.register(SceneState.MAIN_MENU, factory)
        self.assertEqual(calls, 0)

    def test_change_scene_instantiates_injects_manager_and_enters_with_empty_context(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='menu'))

        manager.change_scene(SceneState.MAIN_MENU)

        self.assertEqual(manager.current_state, SceneState.MAIN_MENU)
        self.assertIsNone(manager.previous_state)
        self.assertIsInstance(manager.current_scene, FakeScene)
        scene = manager.current_scene
        assert isinstance(scene, FakeScene)
        self.assertIs(scene.manager, manager)
        self.assertEqual(scene.enter_calls, [{}])

    def test_change_scene_passes_shallow_copy_of_context(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.TRUCO, lambda mgr: FakeScene(mgr, name='truco'))

        dados: SceneContext = {'mesa_id': 1, 'adversario': 'Zé'}
        manager.change_scene(SceneState.TRUCO, context=dados)
        dados['mesa_id'] = 999

        scene = manager.current_scene
        assert isinstance(scene, FakeScene)
        self.assertEqual(scene.enter_calls, [{'mesa_id': 1, 'adversario': 'Zé'}])

    def test_transition_calls_on_exit_before_on_enter_and_updates_previous_state(self) -> None:
        manager = SceneManager()
        log: list[str] = []
        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='A', log=log))
        manager.register(SceneState.BAR_MAP, lambda mgr: FakeScene(mgr, name='B', log=log))

        manager.change_scene(SceneState.MAIN_MENU)
        log.clear()

        manager.change_scene(SceneState.BAR_MAP, {'spawn': 'porta'})

        self.assertEqual(log, ['A.exit', 'B.enter'])
        self.assertEqual(manager.current_state, SceneState.BAR_MAP)
        self.assertEqual(manager.previous_state, SceneState.MAIN_MENU)

    def test_revisiting_state_reuses_cached_instance(self) -> None:
        manager = SceneManager()
        factory_calls = 0

        def make_menu(mgr: SceneManager) -> Scene:
            nonlocal factory_calls
            factory_calls += 1
            return FakeScene(mgr, name='menu')

        manager.register(SceneState.MAIN_MENU, make_menu)
        manager.register(SceneState.BAR_MAP, lambda mgr: FakeScene(mgr, name='bar'))

        manager.change_scene(SceneState.MAIN_MENU, {'visit': 1})
        first_instance = manager.current_scene

        manager.change_scene(SceneState.BAR_MAP)
        manager.change_scene(SceneState.MAIN_MENU, {'visit': 2})

        self.assertEqual(factory_calls, 1)
        self.assertIs(manager.current_scene, first_instance)
        assert isinstance(first_instance, FakeScene)
        self.assertEqual(first_instance.enter_calls, [{'visit': 1}, {'visit': 2}])

    def test_reregistering_state_invalidates_cached_instance(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='old'))
        manager.change_scene(SceneState.MAIN_MENU)
        old_instance = manager.current_scene

        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='new'))
        manager.change_scene(SceneState.MAIN_MENU)
        new_instance = manager.current_scene

        self.assertIsNot(new_instance, old_instance)
        assert isinstance(new_instance, FakeScene)
        self.assertEqual(new_instance.name, 'new')

    def test_reentering_same_state_runs_lifecycle_and_preserves_previous_state(self) -> None:
        manager = SceneManager()
        log: list[str] = []
        manager.register(SceneState.BAR_MAP, lambda mgr: FakeScene(mgr, name='bar', log=log))
        manager.register(SceneState.CUTSCENE, lambda mgr: FakeScene(mgr, name='cutscene', log=log))

        manager.change_scene(SceneState.BAR_MAP)
        manager.change_scene(SceneState.CUTSCENE, {'dialogo': 'parte_1'})
        cutscene_instance = manager.current_scene
        log.clear()

        manager.change_scene(SceneState.CUTSCENE, {'dialogo': 'parte_2'})

        self.assertIs(manager.current_scene, cutscene_instance)
        self.assertEqual(log, ['cutscene.exit', 'cutscene.enter'])
        self.assertEqual(manager.previous_state, SceneState.BAR_MAP)
        assert isinstance(cutscene_instance, FakeScene)
        self.assertEqual(
            cutscene_instance.enter_calls,
            [{'dialogo': 'parte_1'}, {'dialogo': 'parte_2'}],
        )

    def test_change_scene_unregistered_raises_value_error_without_corrupting_state(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='menu'))
        manager.change_scene(SceneState.MAIN_MENU)
        active_scene = manager.current_scene
        assert isinstance(active_scene, FakeScene)

        with self.assertRaises(ValueError):
            manager.change_scene(SceneState.VICTORY)

        self.assertEqual(manager.current_state, SceneState.MAIN_MENU)
        self.assertIs(manager.current_scene, active_scene)
        self.assertEqual(active_scene.exit_count, 0)

    def test_go_back_returns_to_previous_state_and_passes_context(self) -> None:
        manager = SceneManager()
        with self.assertRaises(ValueError):
            manager.go_back()

        manager.register(SceneState.MAIN_MENU, lambda mgr: FakeScene(mgr, name='menu'))
        manager.register(SceneState.BAR_MAP, lambda mgr: FakeScene(mgr, name='bar'))

        manager.change_scene(SceneState.MAIN_MENU)
        manager.change_scene(SceneState.BAR_MAP)
        manager.go_back({'motivo': 'voltar'})

        self.assertEqual(manager.current_state, SceneState.MAIN_MENU)
        self.assertEqual(manager.previous_state, SceneState.BAR_MAP)
        menu_scene = manager.current_scene
        assert isinstance(menu_scene, FakeScene)
        self.assertEqual(menu_scene.enter_calls[-1], {'motivo': 'voltar'})

    def test_manager_delegates_loop_methods_to_active_scene(self) -> None:
        manager = SceneManager()
        manager.register(SceneState.BAR_MAP, lambda mgr: FakeScene(mgr, name='bar'))
        manager.change_scene(SceneState.BAR_MAP)

        events = [pygame.event.Event(pygame.USEREVENT)]
        surface = pygame.Surface((10, 10))
        manager.handle_events(events)
        manager.update(0.016)
        manager.draw(surface)

        scene = manager.current_scene
        assert isinstance(scene, FakeScene)
        self.assertEqual(scene.handled_events, [events])
        self.assertEqual(scene.updated_dts, [0.016])
        self.assertEqual(scene.drawn_surfaces, [surface])

    def test_scene_can_trigger_decoupled_transition_via_manager(self) -> None:
        class TriggerScene(FakeScene):
            def handle_events(self, events: list[pygame.event.Event]) -> None:
                super().handle_events(events)
                if events:
                    self.manager.change_scene(SceneState.TRUCO, {'mesa_id': 2})

            def update(self, dt: float) -> None:
                super().update(dt)
                self.manager.change_scene(SceneState.INVENTORY, {'from_update': True})

        class RedirectScene(FakeScene):
            def on_enter(self, context: SceneContext | None = None) -> None:
                super().on_enter(context)
                self.manager.change_scene(SceneState.VICTORY, {'redirected': True})

        manager = SceneManager()
        manager.register(SceneState.BAR_MAP, lambda mgr: TriggerScene(mgr, name='trigger'))
        manager.register(SceneState.TRUCO, lambda mgr: FakeScene(mgr, name='truco'))
        manager.register(SceneState.INVENTORY, lambda mgr: FakeScene(mgr, name='inventory'))
        manager.register(SceneState.CUTSCENE, lambda mgr: RedirectScene(mgr, name='redirect'))
        manager.register(SceneState.VICTORY, lambda mgr: FakeScene(mgr, name='victory'))

        manager.change_scene(SceneState.BAR_MAP)
        manager.handle_events([pygame.event.Event(pygame.USEREVENT)])
        self.assertEqual(manager.current_state, SceneState.TRUCO)
        truco = manager.current_scene
        assert isinstance(truco, FakeScene)
        self.assertEqual(truco.enter_calls[-1], {'mesa_id': 2})

        manager.change_scene(SceneState.BAR_MAP)
        manager.update(0.016)
        self.assertEqual(manager.current_state, SceneState.INVENTORY)
        inv = manager.current_scene
        assert isinstance(inv, FakeScene)
        self.assertEqual(inv.enter_calls[-1], {'from_update': True})

        manager.change_scene(SceneState.CUTSCENE)
        self.assertEqual(manager.current_state, SceneState.VICTORY)
        self.assertEqual(manager.previous_state, SceneState.CUTSCENE)
        victory = manager.current_scene
        assert isinstance(victory, FakeScene)
        self.assertEqual(victory.enter_calls[-1], {'redirected': True})


if __name__ == '__main__':
    unittest.main()
