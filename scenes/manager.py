"""Define os contratos base de cenas e o gerenciador central (FSM)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum

import pygame

from core.audio import AudioManager
from core.game_state import GameState


class SceneState(Enum):
    """Estados oficiais suportados pelo gerenciador de cenas."""

    MAIN_MENU = 'main_menu'
    BAR_MAP = 'bar_map'
    CUTSCENE = 'cutscene'
    TRUCO = 'truco'
    VICTORY = 'victory'
    DEFEAT = 'defeat'


type SceneContext = dict[str, object]
type SceneFactory = Callable[[SceneManager], Scene]


class Scene(ABC):
    """Classe base abstrata para todas as cenas do jogo."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa a cena com referência ao gerenciador central.

        Args:
            manager: Instância do `SceneManager` responsável pelas transições.
        """
        self.manager: SceneManager = manager

    @property
    def game_state(self) -> GameState:
        """Retorna a instância compartilhada de `GameState` do gerenciador."""
        return self.manager.game_state

    @abstractmethod
    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa os eventos de entrada do quadro atual.

        Args:
            events: Lista de eventos coletados pelo loop principal do Pygame.
        """

    @abstractmethod
    def update(self, dt: float) -> None:
        """Atualiza a lógica da cena para o intervalo de tempo decorrido.

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Desenha os elementos da cena na superfície de destino.

        Args:
            surface: Superfície principal onde a cena deve ser renderizada.
        """

    @abstractmethod
    def on_enter(self, context: SceneContext | None = None) -> None:
        """Executa ações de inicialização quando a cena se torna ativa.

        Args:
            context: Dicionário opcional com dados de contexto da transição.
        """

    @abstractmethod
    def on_exit(self) -> None:
        """Executa limpeza ou salvamento leve ao sair da cena."""


class SceneManager:
    """Máquina de estados finitos responsável por alternar entre cenas."""

    def __init__(self, game_state: GameState | None = None) -> None:
        """Inicializa o gerenciador sem cenas registradas ou ativas.

        Args:
            game_state: Estado global compartilhado entre as cenas. Se omitido,
                uma nova instância de `GameState` é criada automaticamente.
        """
        self._factories: dict[SceneState, SceneFactory] = {}
        self._instances: dict[SceneState, Scene] = {}
        self._current_state: SceneState | None = None
        self._current_scene: Scene | None = None
        self._previous_state: SceneState | None = None
        self._game_state: GameState = game_state if game_state is not None else GameState()
        # áudio compartilhado; `None` até o `main.py` atribuir o `AudioManager`
        self.audio: AudioManager | None = None

    @property
    def current_state(self) -> SceneState | None:
        """Retorna o estado da cena atualmente ativa."""
        return self._current_state

    @property
    def current_scene(self) -> Scene | None:
        """Retorna a instância da cena atualmente ativa."""
        return self._current_scene

    @property
    def previous_state(self) -> SceneState | None:
        """Retorna o último estado distinto visitado antes do estado atual."""
        return self._previous_state

    @property
    def game_state(self) -> GameState:
        """Retorna o estado global compartilhado da campanha."""
        return self._game_state

    def register(self, state: SceneState, factory: SceneFactory) -> None:
        """Registra a fábrica responsável por instanciar a cena de um estado.

        Se já houver uma instância em cache para o estado informado, ela é
        descartada para que a nova fábrica seja usada na próxima entrada.

        Args:
            state: Estado associado à fábrica.
            factory: Função ou classe que recebe `SceneManager` e retorna `Scene`.
        """
        self._factories[state] = factory
        self._instances.pop(state, None)

    def reset_scene(self, state: SceneState) -> None:
        """Reseta a instância em cache do estado informado, caso exista e suporte `reset`.

        Args:
            state: Estado da cena que deve ser reinicializada.
        """
        scene = self._instances.get(state)
        if scene is not None and hasattr(scene, 'reset') and callable(scene.reset):
            scene.reset()

    def change_scene(self, state: SceneState, context: SceneContext | None = None) -> None:
        """Alterna a cena ativa para o estado informado, repassando contexto.

        Args:
            state: Estado de destino registrado previamente.
            context: Dados opcionais entregues ao método `on_enter` da cena.

        Raises:
            ValueError: Se o estado de destino não tiver fábrica registrada.
        """
        if state not in self._factories:
            raise ValueError(f'Estado de cena não registrado: {state.name}')

        if self._current_scene is not None:
            self._current_scene.on_exit()

        if self._current_state is not None and self._current_state != state:
            self._previous_state = self._current_state

        if state not in self._instances:
            self._instances[state] = self._factories[state](self)

        next_scene = self._instances[state]
        self._current_state = state
        self._current_scene = next_scene

        payload: SceneContext = dict(context) if context is not None else {}
        next_scene.on_enter(payload)

    def go_back(self, context: SceneContext | None = None) -> None:
        """Retorna para o último estado distinto registrado em `previous_state`.

        Args:
            context: Dados opcionais entregues ao método `on_enter` da cena.

        Raises:
            ValueError: Se não houver estado anterior para retornar.
        """
        if self._previous_state is None:
            raise ValueError('Não há cena anterior para retornar.')

        self.change_scene(self._previous_state, context=context)

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Delega os eventos do quadro para a cena ativa, se houver.

        Args:
            events: Lista de eventos coletados no quadro atual.
        """
        if self._current_scene is not None:
            self._current_scene.handle_events(events)

    def update(self, dt: float) -> None:
        """Delega a atualização lógica do quadro para a cena ativa, se houver.

        Args:
            dt: Tempo decorrido desde o último quadro, em segundos.
        """
        if self._current_scene is not None:
            self._current_scene.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        """Delega a renderização do quadro para a cena ativa, se houver.

        Args:
            surface: Superfície onde a cena ativa será desenhada.
        """
        if self._current_scene is not None:
            self._current_scene.draw(surface)
