import unittest
from dataclasses import replace

import pygame

from core.scene_manager import SceneManager, SceneState
from core.truco.bots import BotActionType, BotDecision, PartnerSignal
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import SeatPosition, TeamScores
from demo_sinais import DemoBot, demo_engine, next_action
from scenes.truco_match import TrucoScene
from ui.truco_signals import TrucoSignals, _profile

LEFT, TOP, RIGHT = SeatPosition.LEFT, SeatPosition.TOP, SeatPosition.RIGHT


def key(code):
    return pygame.event.Event(pygame.KEYDOWN, key=code)


def click(pos, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def with_feedback(state, seat, speech=None, tell=None, **kwargs):
    players = []
    for player in state.players:
        if player.seat == seat:
            bot = DemoBot(
                player.player_id, player.bot_state.role, last_speech=speech, tell=tell, **kwargs
            )
            player = replace(player, bot_state=bot)
        players.append(player)
    return replace(state, players=tuple(players))


class TrucoSignalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        self.engine = PaulistaTrucoEngine()
        self.ui = TrucoSignals()
        self.state = self.engine.get_state()

    def test_four_shortcuts_and_clicks_reach_real_partner(self):
        bindings = (
            (pygame.K_F1, PartnerSignal.WIN_FIRST),
            (pygame.K_F2, PartnerSignal.HOLD_WEAK),
            (pygame.K_F3, PartnerSignal.CAN_TRUCO),
            (pygame.K_F4, PartnerSignal.HAVE_MANILHA),
        )
        for code, signal in bindings:
            for event in (key(code), click(self.ui.buttons[signal].center)):
                with self.subTest(code=code, event=event):
                    engine = demo_engine()
                    self.assertEqual(engine.get_state().human_player.player_id, 'garto')
                    self.assertTrue(self.ui.handle_event(event, engine))
                    state = engine.get_state()
                    self.assertEqual(state.round_state.last_signal, signal)
                    self.assertEqual(state.get_player('partner').bot_state.pending_signal, signal)

    def test_uses_current_human_id_and_accepts_signals_during_bet(self):
        self.engine.request_truco('rival_1')
        self.assertTrue(self.ui.handle_event(key(pygame.K_F2), self.engine))
        self.assertEqual(self.engine.get_state().round_state.last_signal, PartnerSignal.HOLD_WEAK)

    def test_unrelated_controls_pass_through(self):
        pos = self.ui.buttons[PartnerSignal.WIN_FIRST].center
        for event in (click(pos, 3), click((640, 360)), key(pygame.K_t), key(pygame.K_i)):
            self.assertFalse(self.ui.handle_event(event, self.engine))
        self.assertIsNone(self.engine.get_state().round_state.last_signal)

    def test_inactive_match_ignores_signals(self):
        for engine in (
            PaulistaTrucoEngine(auto_start=False),
            PaulistaTrucoEngine(initial_scores=TeamScores(team_a=12)),
        ):
            self.assertFalse(self.ui.handle_event(key(pygame.K_F1), engine))
            self.assertIsNone(engine.get_state().round_state.last_signal)

    def test_bubbles_expire_independently_without_replaying_persistent_text(self):
        state = with_feedback(self.state, LEFT, 'Truco!', 'Pisca')
        self.ui.update(0, state)
        state = with_feedback(state, TOP, 'Pode deixar!')
        self.ui.update(1, state)
        self.assertEqual(self.ui.bubbles[LEFT].tell, 'Pisca')
        self.ui.update(1.49, state)
        self.assertIn(LEFT, self.ui.bubbles)
        self.ui.update(0.02, state)
        self.assertEqual(set(self.ui.bubbles), {TOP})
        self.ui.update(1, state)
        self.ui.update(5, state)
        self.assertFalse(self.ui.bubbles)

    def test_gesture_alone_does_not_disclose_bluff_or_repeat_expired_speech(self):
        state = with_feedback(self.state, RIGHT, 'Vai correr?', is_bluffing=True)
        self.ui.update(0, state)
        self.ui.update(3, state)
        state = with_feedback(state, RIGHT, 'Vai correr?', 'Treme', is_bluffing=True)
        self.ui.update(0, state)
        self.assertEqual(self.ui.bubbles[RIGHT].speech, '')
        self.assertEqual(self.ui.bubbles[RIGHT].tell, 'Treme')
        self.ui.update(0, with_feedback(state, LEFT, is_bluffing=True))
        self.assertNotIn(LEFT, self.ui.bubbles)

    def test_late_gesture_does_not_extend_speech(self):
        state = with_feedback(self.state, RIGHT, 'Truco!')
        self.ui.update(0, state)
        state = with_feedback(state, RIGHT, 'Truco!', 'Pisca')
        self.ui.update(2, state)
        self.ui.update(0.5, state)
        self.assertEqual(self.ui.bubbles[RIGHT].speech, '')
        self.assertEqual(self.ui.bubbles[RIGHT].tell, 'Pisca')
        self.ui.update(2, state)
        self.assertNotIn(RIGHT, self.ui.bubbles)

    def test_identical_actions_are_new_events(self):
        decision = BotDecision(BotActionType.FOLD_TRUCO)
        self.ui.on_bot_action(self.state, 'rival_1', decision)
        self.ui.update(2, self.state)
        self.ui.on_bot_action(self.state, 'rival_1', decision)
        self.ui.update(1, self.state)
        self.assertEqual(self.ui.bubbles[RIGHT].speech, 'Corro!')

    def test_new_hand_clears_signal_and_stale_speech(self):
        self.ui.handle_event(key(pygame.K_F3), self.engine)
        self.ui.update(0, with_feedback(self.engine.get_state(), TOP, 'Recebi!'))
        new_hand = with_feedback(self.engine.start_hand(), TOP, 'Recebi!')
        self.ui.update(0, new_hand)
        self.assertIsNone(new_hand.round_state.last_signal)
        self.assertFalse(self.ui.bubbles)

    def test_profiles_are_optional_and_include_sober_and_boss(self):
        self.assertEqual(_profile(self.state.get_player('rival_1').bot_state), '')
        for style, level, expected in (
            ('BOSS', 0, 'Chefe  /  Sóbrio'),
            ('AGGRESSIVE', 0.2, 'Agressivo  /  Bebedeira leve'),
            ('CALCULATING', 0.5, 'Calculista  /  Bebedeira média'),
            ('CHAOTIC', 1, 'Caótico  /  Bebedeira alta'),
        ):
            state = with_feedback(self.state, LEFT, archetype=style, drunk_level=level)
            self.assertEqual(_profile(state.get_player('rival_2').bot_state), expected)

    def test_overlay_preserves_center_and_fits_screen_even_with_long_text(self):
        screen = pygame.Surface((1280, 720))
        state = self.engine.send_signal(self.state.human_player.player_id, PartnerSignal.CAN_TRUCO)
        for seat in (LEFT, RIGHT, TOP):
            state = with_feedback(state, seat, 'Uma provocação longa! ' * 20, 'Treme ' * 40)
        self.ui.update(0, state)
        self.ui.draw(screen, state)
        self.assertTrue(screen.get_rect().contains(self.ui.panel))
        for x, y in self.ui.anchors.values():
            self.assertNotEqual(screen.get_at((x, y))[:3], (0, 0, 0))
            self.assertNotEqual(screen.get_at((x, y + 39))[:3], (0, 0, 0))
        center = screen.subsurface((330, 170, 620, 350))
        self.assertEqual(
            pygame.mask.from_threshold(center, (0, 0, 0), (1, 1, 1, 255)).count(),
            center.get_width() * center.get_height(),
        )

    def test_scene_runs_demo_sequence_and_resets(self):
        manager = SceneManager()
        manager.register(SceneState.TRUCO, TrucoScene)
        manager.change_scene(SceneState.TRUCO, {'engine': demo_engine()})
        scene = manager.current_scene
        screen = pygame.Surface((1280, 720))
        manager.handle_events([key(pygame.K_F4)])
        for _ in range(3):
            next_action(scene)
            manager.update(0.1)
            manager.draw(screen)
        self.assertEqual(scene.signals.bubbles[RIGHT].tell, 'Desvia o olhar')
        self.assertEqual(scene.signals.bubbles[TOP].speech, 'Vale 6!')
        self.assertEqual(scene.signals.bubbles[LEFT].speech, 'Aceito, ué!')
        self.assertEqual(scene.engine.get_state().round_state.bet.current_value, 6)
        next_action(scene)
        manager.update(0.1)
        self.assertFalse(scene.signals.bubbles)
        self.assertIsNone(scene.engine.get_state().round_state.last_signal)
