"""Demonstra a issue 21 com apostas reais e reações roteirizadas. Execute python demo_sinais.py."""

from dataclasses import dataclass, replace

import pygame

from core.scene_manager import SceneManager, SceneState
from core.truco.bots import BotActionType, BotDecision, BotState
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.states import MatchState, SeatPosition, TrucoResponse
from scenes.truco_match import TrucoScene


@dataclass(frozen=True)
class DemoBot(BotState):
    """Dados de exemplo do contrato da issue 13, restritos à demonstração."""

    archetype: str = ''
    drunk_level: float = 0
    tell: str | None = None


class DemoEngine(PaulistaTrucoEngine):
    """Acrescenta pistas ao estado público da demonstração conforme a aposta real."""

    def get_state(self) -> MatchState:
        """Simula as expressões que a IA fornecerá em BotState."""
        state = super().get_state()
        bet = state.round_state.bet
        players = []
        for player in state.players:
            bot = player.bot_state
            if player.seat == SeatPosition.RIGHT and bet.pending_value == 3:
                bot = replace(bot, last_speech='Truco! Vai encarar?', tell='Desvia o olhar')
            elif player.seat == SeatPosition.LEFT and bet.current_value == 6:
                bot = replace(bot, tell='Soluça e ri')
            players.append(replace(player, bot_state=bot))
        return replace(state, players=tuple(players))


def demo_engine() -> PaulistaTrucoEngine:
    """Monta a mesa de exemplo sem alterar os jogadores padrão do projeto."""
    players = []
    for player in PaulistaTrucoEngine(auto_start=False).get_state().players:
        if player.is_human:
            player = replace(player, player_id='garto', name='Gartô')
        elif bot := player.bot_state:
            if player.seat == SeatPosition.LEFT:
                bot = DemoBot(bot.player_id, bot.role, archetype='CHAOTIC', drunk_level=0.8)
            elif player.seat == SeatPosition.RIGHT:
                bot = DemoBot(bot.player_id, bot.role, archetype='CALCULATING', drunk_level=0.3)
            player = replace(player, bot_state=bot)
        players.append(player)
    return DemoEngine(players=tuple(players))


def next_action(scene: TrucoScene) -> None:
    """Alterna pedido, aumento e resposta para testar os balões sem depender da IA."""
    engine = scene.engine
    hand = engine.get_state().round_state
    if hand.bet.current_value == 6 and not hand.bet.awaiting_response:
        engine.start_hand()
        return
    if not hand.bet.awaiting_response:
        engine.request_truco('rival_1')
        scene.on_bot_action('rival_1', BotDecision(BotActionType.REQUEST_TRUCO))
    elif hand.bet.pending_value == 3:
        engine.respond_truco('partner', TrucoResponse.RAISE)
        scene.on_bot_action('partner', BotDecision(BotActionType.RAISE_TRUCO))
    else:
        engine.respond_truco('rival_2', TrucoResponse.ACCEPT)
        scene.on_bot_action(
            'rival_2', BotDecision(BotActionType.ACCEPT_TRUCO, speech='Aceito, ué!')
        )


def main() -> None:
    """Abre a mesa pelo gerenciador de cenas do jogo."""
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption('O Bar do Truco | Demonstração de sinais')
    manager = SceneManager()
    manager.register(SceneState.TRUCO, TrucoScene)
    manager.change_scene(SceneState.TRUCO, {'engine': demo_engine()})
    scene = manager.current_scene
    assert isinstance(scene, TrucoScene)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 23)
    running = True
    while running:
        dt = clock.tick(60) / 1000
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                next_action(scene)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_n:
                scene.engine.start_hand()
        manager.handle_events(events)
        manager.update(dt)
        manager.draw(screen)
        screen.blit(
            font.render('DEMONSTRAÇÃO  /  Reações simuladas', True, (245, 213, 147)), (940, 544)
        )
        controls = [
            ('Clique ou F1 a F4', 'Enviar sinal'),
            ('Espaço', 'Avançar aposta'),
            ('N', 'Nova mão'),
            ('Esc', 'Sair'),
        ]
        for i, (key, label) in enumerate(controls):
            y = 579 + i * 29
            screen.blit(font.render(key, True, (245, 213, 147)), (940, y))
            screen.blit(font.render(label, True, (255, 243, 207)), (1090, y))
        pygame.display.flip()
    pygame.quit()


if __name__ == '__main__':
    main()
