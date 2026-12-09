"""Ponto de entrada do jogo O Bar do Truco."""

from __future__ import annotations

import pygame

from core.audio import AudioManager
from core.game_state import GameState
from core.settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, TITLE
from scenes.bar_map import BarMapScene
from scenes.dialogue import DialogueScene
from scenes.manager import SceneManager, SceneState
from scenes.placeholders import PlaceholderScene


def _build_scene_manager(game_state: GameState) -> SceneManager:
    """Instancia e registra todas as cenas disponíveis no gerenciador.

    Args:
        game_state: Estado global compartilhado da campanha do jogador.

    Returns:
        Instância configurada de `SceneManager` com todas as cenas registradas.
    """
    manager = SceneManager(game_state=game_state)
    manager.register(
        SceneState.MAIN_MENU,
        lambda m: PlaceholderScene(
            m,
            title='O Bar do Truco - Menu Inicial',
            next_state=SceneState.BAR_MAP,
        ),
    )
    manager.register(SceneState.BAR_MAP, BarMapScene)
    manager.register(SceneState.CUTSCENE, DialogueScene)
    manager.register(
        SceneState.TRUCO,
        lambda m: PlaceholderScene(m, title='Mesa de Truco 2v2 (Placeholder)'),
    )
    manager.register(
        SceneState.INVENTORY,
        lambda m: PlaceholderScene(m, title='Inventário (Placeholder)'),
    )
    manager.register(
        SceneState.VICTORY,
        lambda m: PlaceholderScene(m, title='Vitória! Dívida Perdoada'),
    )
    manager.register(
        SceneState.DEFEAT,
        lambda m: PlaceholderScene(m, title='Derrota - Tente Novamente'),
    )
    return manager


# trilha de cada cena; a mesa de truco usa a trilha final quando o Boss já foi liberado
SCENE_MUSIC: dict[SceneState, str] = {
    SceneState.MAIN_MENU: 'menu',
    SceneState.BAR_MAP: 'bar',
    SceneState.CUTSCENE: 'bar',
    SceneState.TRUCO: 'bar',
    SceneState.INVENTORY: 'bar',
    SceneState.VICTORY: 'menu',
    SceneState.DEFEAT: 'menu',
}

# efeito tocado ao entrar nas telas finais
SCENE_SFX: dict[SceneState, str] = {
    SceneState.VICTORY: 'victory',
    SceneState.DEFEAT: 'defeat',
}


def _sync_audio(
    audio: AudioManager,
    manager: SceneManager,
    game_state: GameState,
    last: tuple[SceneState | None, int, int],
) -> tuple[SceneState | None, int, int]:
    """Toca trilha e efeitos conforme a troca de cena e o ganho de moedas e itens.

    Args:
        audio: Gerenciador de áudio do jogo.
        manager: Gerenciador de cenas, para saber a cena atual.
        game_state: Estado global, para detectar moedas e itens novos.
        last: Cena, moedas e itens observados no quadro anterior.

    Returns:
        Cena, moedas e itens observados neste quadro.
    """
    state = manager.current_state
    coins = game_state.coins
    items = game_state.inventory.count
    last_state, last_coins, last_items = last

    if state is not None and state != last_state:
        music = SCENE_MUSIC.get(state)
        if state is SceneState.TRUCO and game_state.is_boss_unlocked:
            music = 'final'
        if music is not None:
            audio.play_music(music)
        if state in SCENE_SFX:
            audio.play_sfx(SCENE_SFX[state])
    if coins > last_coins:
        audio.play_sfx('coin')
    if items > last_items:
        audio.play_sfx('collect')
    return state, coins, items


def main() -> None:
    """Inicializa o Pygame, configura as cenas e executa o loop principal."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    audio = AudioManager()
    game_state = GameState()
    manager = _build_scene_manager(game_state)
    manager.change_scene(SceneState.MAIN_MENU)
    last_audio: tuple[SceneState | None, int, int] = (None, 0, 0)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            audio.handle_event(event)

        manager.handle_events(events)
        manager.update(dt)
        last_audio = _sync_audio(audio, manager, game_state, last_audio)
        manager.draw(screen)
        audio.draw_mute_indicator(screen)
        pygame.display.flip()

    audio.shutdown()
    pygame.quit()


if __name__ == '__main__':
    main()
