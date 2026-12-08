"""Ponto de entrada do jogo O Bar do Truco."""

from __future__ import annotations

import pygame

from core.game_state import GameState
from core.settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, TITLE
from scenes.bar_map import BarMapScene
from scenes.manager import SceneManager, SceneState
from scenes.placeholders import PlaceholderScene


def _build_scene_manager(game_state: GameState) -> SceneManager:
    """Instancia e registra todas as cenas disponíveis no gerenciador.

    Args:
        game_state: Estado global compartilhado da campanha do jogador.

    Returns:
        Instância configurada de `SceneManager` com todas as cenas registradas.
    """
    _ = game_state  # Reservado para injeção quando as cenas finais consumirem GameState.
    manager = SceneManager()
    manager.register(
        SceneState.MAIN_MENU,
        lambda m: PlaceholderScene(
            m,
            title='O Bar do Truco - Menu Inicial',
            next_state=SceneState.BAR_MAP,
        ),
    )
    manager.register(SceneState.BAR_MAP, BarMapScene)
    manager.register(
        SceneState.CUTSCENE,
        lambda m: PlaceholderScene(m, title='Cutscene / Diálogo (Placeholder)'),
    )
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


def main() -> None:
    """Inicializa o Pygame, configura as cenas e executa o loop principal."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    game_state = GameState()
    manager = _build_scene_manager(game_state)
    manager.change_scene(SceneState.MAIN_MENU)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        manager.handle_events(events)
        manager.update(dt)
        manager.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == '__main__':
    main()
