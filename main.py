"""Ponto de entrada do jogo O Bar do Truco."""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from core.audio import AudioManager
from core.game_state import GameState
from core.settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, TITLE
from scenes.bar_map import BarMapScene
from scenes.dialogue import DialogueScene
from scenes.end_screen import EndScreenScene
from scenes.main_menu import MainMenuScene
from scenes.manager import SceneManager, SceneState
from scenes.truco_match import BOSS_TABLE_ID, TrucoScene
from ui.mute_indicator import MuteIndicator


def _build_scene_manager(game_state: GameState) -> SceneManager:
    """Instancia e registra todas as cenas disponíveis no gerenciador.

    Args:
        game_state: Estado global compartilhado da campanha do jogador.

    Returns:
        Instância configurada de `SceneManager` com todas as cenas registradas.
    """
    manager = SceneManager(game_state=game_state)
    manager.register(SceneState.MAIN_MENU, MainMenuScene)
    manager.register(SceneState.BAR_MAP, BarMapScene)
    manager.register(SceneState.CUTSCENE, DialogueScene)
    manager.register(SceneState.TRUCO, TrucoScene)
    manager.register(SceneState.VICTORY, EndScreenScene)
    manager.register(SceneState.DEFEAT, EndScreenScene)
    return manager


# trilha de cada cena; a mesa do desafio final (`boss_ovudo`) sobrescreve com `'final'`
SCENE_MUSIC: dict[SceneState, str] = {
    SceneState.MAIN_MENU: 'menu',
    SceneState.BAR_MAP: 'bar',
    SceneState.CUTSCENE: 'bar',
    SceneState.TRUCO: 'bar',
    SceneState.VICTORY: 'menu',
    SceneState.DEFEAT: 'menu',
}

# efeito tocado ao entrar nas telas finais
SCENE_SFX: dict[SceneState, str] = {
    SceneState.VICTORY: 'victory',
    SceneState.DEFEAT: 'defeat',
}

# atraso para tocar `'collect'` logo após `'coin'` quando ambos são ganhos no mesmo quadro
REWARD_SFX_DELAY: float = 0.32


@dataclass
class _AudioSyncState:
    """Snapshot do quadro anterior para sincronizar trilhas e efeitos sonoros."""

    scene: SceneState | None = None
    music: str | None = None
    coins: int = 0
    items: int = 0
    pending_sfx: str | None = None
    pending_sfx_timer: float = 0.0


def _resolve_scene_music(state: SceneState, manager: SceneManager) -> str | None:
    """Escolhe a trilha sonora da cena ativa considerando a mesa atual no Truco."""
    if (
        state is SceneState.TRUCO
        and getattr(manager.current_scene, 'table_id', None) == BOSS_TABLE_ID
    ):
        return 'final'
    return SCENE_MUSIC.get(state)


def _sync_audio(
    audio: AudioManager,
    manager: SceneManager,
    game_state: GameState,
    last: _AudioSyncState,
    dt: float = 0.0,
) -> _AudioSyncState:
    """Toca trilha e efeitos conforme a troca de cena, mesa ativa e ganho de moedas/itens.

    Args:
        audio: Gerenciador de áudio do jogo.
        manager: Gerenciador de cenas, para saber a cena e mesa ativas.
        game_state: Estado global, para detectar moedas e itens novos.
        last: Estado de áudio observado no quadro anterior.
        dt: Tempo decorrido desde o último quadro, em segundos.

    Returns:
        Estado de áudio atualizado neste quadro.
    """
    state = manager.current_state
    coins = game_state.coins
    items = game_state.inventory.count
    music = _resolve_scene_music(state, manager) if state is not None else None
    pending_sfx = last.pending_sfx
    pending_timer = last.pending_sfx_timer

    if state is not None and (state != last.scene or music != last.music):
        if music is not None:
            audio.play_music(music)
        if state != last.scene and state in SCENE_SFX:
            audio.play_sfx(SCENE_SFX[state])

    if state is SceneState.MAIN_MENU or coins < last.coins or items < last.items:
        pending_sfx = None
        pending_timer = 0.0
    elif pending_sfx is not None:
        pending_timer -= dt
        if pending_timer <= 0.0:
            audio.play_sfx(pending_sfx)
            pending_sfx = None
            pending_timer = 0.0

    gained_coin = coins > last.coins
    gained_item = items > last.items
    if gained_coin and gained_item:
        audio.play_sfx('coin')
        pending_sfx = 'collect'
        pending_timer = REWARD_SFX_DELAY
    elif gained_coin:
        audio.play_sfx('coin')
    elif gained_item:
        audio.play_sfx('collect')

    return _AudioSyncState(
        scene=state,
        music=music,
        coins=coins,
        items=items,
        pending_sfx=pending_sfx,
        pending_sfx_timer=pending_timer,
    )


def main() -> None:
    """Inicializa o Pygame, configura as cenas e executa o loop principal."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    audio = AudioManager()
    mute_indicator = MuteIndicator()
    game_state = GameState()
    manager = _build_scene_manager(game_state)
    # deixa o áudio ao alcance das cenas: `self.manager.audio.play_sfx(...)`
    manager.audio = audio
    manager.change_scene(SceneState.MAIN_MENU)
    last_audio = _AudioSyncState()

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
        last_audio = _sync_audio(audio, manager, game_state, last_audio, dt)
        manager.draw(screen)
        if audio.muted:
            mute_indicator.draw(screen)
        pygame.display.flip()

    audio.shutdown()
    pygame.quit()


if __name__ == '__main__':
    main()
