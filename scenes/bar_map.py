"""Cena principal de exploração do Bar do Truco."""

from __future__ import annotations

import pygame

from core.settings import PLAYER_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH, TILE_SIZE
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.assets_loader import AssetLoader
from ui.theme import (
    COLOR_BOSS,
    COLOR_COUNTER,
    COLOR_NPC,
    COLOR_PLAYER,
    COLOR_TABLE,
    COLOR_TEXT,
    COLOR_TEXT_PROMPT,
    COLOR_WALL,
)

# estratégia escolhida: mapa via matriz/grid (20x11 tiles de 64px)
BAR_LAYOUT = [
    'WWWWWWWWWWWWWWWWWWWW',
    'W..BBBBBBBB...W....W',  # B = Balcão | Área direita reservada ao Boss
    'W.............W....W',
    'W..1.......2..W..O.W',  # 1, 2, 3 = Mesas livres | O = Sr. Ovudo Dumpty (Boss)
    'W.............W....W',
    'W........P.........W',  # P = Gartô Baleno (Player)
    'W..................W',
    'W..3..........W....W',
    'W.............W....W',
    'W......N......W....W',  # N = NPC bêbado
    'WWWWWWWWWWWWWWWWWWWW',
]

INTERACTION_MARGIN = 12

_COLOR_OUTSIDE_MAP = (20, 16, 14)
_COLOR_TEXT_SHADOW = (20, 16, 14)

# sprite de cada célula do layout (`ui/pixel_art.py` ou `assets/sprites/*.png`)
_CELL_SPRITES: dict[str, str] = {
    'W': 'wall',
    'B': 'counter',
    '1': 'table',
    '2': 'table',
    '3': 'table',
    'O': 'ovudo',
    'N': 'npc_bebado',
    'P': 'garto',
}

INTERACTION_TARGETS: dict[str, SceneState] = {
    'mesa_1': SceneState.TRUCO,
    'mesa_2': SceneState.TRUCO,
    'mesa_3': SceneState.TRUCO,
    'boss_ovudo': SceneState.TRUCO,
    'npc_bebado': SceneState.CUTSCENE,
}

INTERACTION_LABELS: dict[str, str] = {
    'mesa_1': 'Mesa 1',
    'mesa_2': 'Mesa 2',
    'mesa_3': 'Mesa 3',
    'boss_ovudo': 'Sr. Ovudo Dumpty',
    'npc_bebado': 'NPC Bêbado',
}

# roteiro (`data/dialogues/<id>.json`) exibido antes da partida de cada mesa.
# Ao fim da partida, a cena de truco pode mostrar `<id>_vitoria` ou `<id>_derrota`.
TABLE_DIALOGUES: dict[str, str] = {
    'mesa_1': 'mesa_1',
    'mesa_2': 'mesa_2',
    'mesa_3': 'mesa_3',
    'boss_ovudo': 'desafio_final',
}

_OBSTACLE_COLORS: dict[str, tuple[int, int, int]] = {
    'W': COLOR_WALL,
    'B': COLOR_COUNTER,
}

_INTERACTABLE_SPECS: dict[str, tuple[tuple[int, int, int], str]] = {
    '1': (COLOR_TABLE, 'mesa_1'),
    '2': (COLOR_TABLE, 'mesa_2'),
    '3': (COLOR_TABLE, 'mesa_3'),
    'O': (COLOR_BOSS, 'boss_ovudo'),
    'N': (COLOR_NPC, 'npc_bebado'),
}


class Obstacle(pygame.sprite.Sprite):
    """Representa paredes e objetos sólidos do bar."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        color: tuple[int, int, int],
    ) -> None:
        """Inicializa o obstáculo com posição, dimensões e cor.

        Args:
            x: Posição horizontal inicial em pixels.
            y: Posição vertical inicial em pixels.
            width: Largura do obstáculo em pixels.
            height: Altura do obstáculo em pixels.
            color: Cor RGB usada para preencher a superfície do obstáculo.
        """
        super().__init__()
        self.image = pygame.Surface((width, height))
        self.image.fill(color)
        self.rect = self.image.get_rect(topleft=(x, y))


class Interactable(Obstacle):
    """Objeto sólido que dispara uma transição de cena ao interagir."""

    def __init__(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        color: tuple[int, int, int],
        event_id: str,
        target_state: SceneState,
    ) -> None:
        """Inicializa o objeto interativo com identificador e estado de destino.

        Args:
            x: Posição horizontal inicial em pixels.
            y: Posição vertical inicial em pixels.
            width: Largura do objeto em pixels.
            height: Altura do objeto em pixels.
            color: Cor RGB usada para preencher a superfície do objeto.
            event_id: Identificador do evento enviado no contexto da transição.
            target_state: Estado de destino no `SceneManager` ao interagir.
        """
        super().__init__(x, y, width, height, color)
        self.event_id: str = event_id
        self.target_state: SceneState = target_state


class Player(pygame.sprite.Sprite):
    """Protagonista Gartô Baleno com movimentação WASD/Setas e colisão."""

    def __init__(self, x: int, y: int) -> None:
        """Inicializa o protagonista na posição inicial do mapa.

        Args:
            x: Coordenada horizontal do canto superior esquerdo do tile de spawn.
            y: Coordenada vertical do canto superior esquerdo do tile de spawn.
        """
        super().__init__()
        self.image = pygame.Surface((48, 48))
        self.image.fill(COLOR_PLAYER)
        self.rect = self.image.get_rect(center=(x + TILE_SIZE // 2, y + TILE_SIZE // 2))
        self.pos = pygame.math.Vector2(self.rect.topleft)
        self.speed = PLAYER_SPEED

    def update(self, dt: float, walls: pygame.sprite.Group) -> None:
        """Atualiza a movimentação do jogador e resolve colisões.

        Args:
            dt: Tempo decorrido desde o último frame, em segundos.
            walls: Grupo de sprites sólidos usados na detecção de colisão.
        """
        if dt <= 0:
            return

        keys = pygame.key.get_pressed()
        direction = pygame.math.Vector2(0, 0)

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            direction.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            direction.y += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            direction.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            direction.x += 1

        # normaliza para evitar andar mais rápido na diagonal
        if direction.length() > 0:
            direction = direction.normalize()

        # movimentação e colisão no eixo X
        self.pos.x += direction.x * self.speed * dt
        self.rect.x = round(self.pos.x)
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                if direction.x > 0:
                    self.rect.right = wall.rect.left
                elif direction.x < 0:
                    self.rect.left = wall.rect.right
                self.pos.x = float(self.rect.x)

        # movimentação e colisão no eixo Y
        self.pos.y += direction.y * self.speed * dt
        self.rect.y = round(self.pos.y)
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                if direction.y > 0:
                    self.rect.bottom = wall.rect.top
                elif direction.y < 0:
                    self.rect.top = wall.rect.bottom
                self.pos.y = float(self.rect.y)


class BarMapScene(Scene):
    """Cena principal de exploração do Bar do Truco."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa grupos de sprites, fonte e constrói o layout do bar.

        Args:
            manager: Instância do `SceneManager` responsável pelas transições.
        """
        super().__init__(manager)
        if not pygame.font.get_init():
            pygame.font.init()

        self.walls = pygame.sprite.Group()
        self.interactables = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group()
        self.player: Player | None = None
        self.last_context: SceneContext = {}
        self.font = pygame.font.SysFont('arial', 16, bold=True)
        self.assets = AssetLoader()
        self.floor = self._build_floor()
        self._build_map()

    def _build_floor(self) -> pygame.Surface:
        floor = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        floor.fill(_COLOR_OUTSIDE_MAP)
        tile = self.assets.sprite('floor', (TILE_SIZE, TILE_SIZE))
        for y in range(0, len(BAR_LAYOUT) * TILE_SIZE, TILE_SIZE):
            for x in range(0, len(BAR_LAYOUT[0]) * TILE_SIZE, TILE_SIZE):
                floor.blit(tile, (x, y))
        return floor

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        color: tuple[int, int, int],
        **anchor: tuple[int, int],
    ) -> None:
        label = self.font.render(text, True, color)
        shadow = self.font.render(text, True, _COLOR_TEXT_SHADOW)
        rect = label.get_rect(**anchor)
        surface.blit(shadow, rect.move(2, 2))
        surface.blit(label, rect)

    def _apply_sprite(self, sprite: pygame.sprite.Sprite, cell: str) -> None:
        if sprite.rect is not None:
            sprite.image = self.assets.sprite(_CELL_SPRITES[cell], sprite.rect.size)

    def _build_map(self) -> None:
        for row_idx, row in enumerate(BAR_LAYOUT):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE

                if cell in _OBSTACLE_COLORS:
                    obstacle = Obstacle(x, y, TILE_SIZE, TILE_SIZE, _OBSTACLE_COLORS[cell])
                    self._apply_sprite(obstacle, cell)
                    self.walls.add(obstacle)
                    self.all_sprites.add(obstacle)
                elif cell in _INTERACTABLE_SPECS:
                    color, event_id = _INTERACTABLE_SPECS[cell]
                    obj = Interactable(
                        x,
                        y,
                        TILE_SIZE,
                        TILE_SIZE,
                        color,
                        event_id,
                        INTERACTION_TARGETS[event_id],
                    )
                    self._apply_sprite(obj, cell)
                    self.walls.add(obj)
                    self.interactables.add(obj)
                    self.all_sprites.add(obj)
                elif cell == 'P':
                    self.player = Player(x, y)
                    self._apply_sprite(self.player, cell)
                    self.all_sprites.add(self.player)

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Registra o contexto recebido ao entrar na cena do bar.

        Args:
            context: Dados opcionais da transição recebidos pelo gerenciador.
        """
        self.last_context = dict(context) if context is not None else {}

    def on_exit(self) -> None:
        """Executa limpeza leve ao sair da cena preservando a posição do jogador."""

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa eventos de teclado para interação com objetos.

        Args:
            events: Lista de eventos coletados pelo loop principal do Pygame.
        """
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                self._check_interaction()

    def _get_nearby_interactable(self) -> Interactable | None:
        if self.player is None:
            return None

        interaction_area = self.player.rect.inflate(
            INTERACTION_MARGIN * 2,
            INTERACTION_MARGIN * 2,
        )
        candidates: list[Interactable] = [
            obj
            for obj in self.interactables
            if isinstance(obj, Interactable) and interaction_area.colliderect(obj.rect)
        ]
        if not candidates:
            return None

        px, py = self.player.rect.center
        return min(
            candidates,
            key=lambda obj: (obj.rect.centerx - px) ** 2 + (obj.rect.centery - py) ** 2,
        )

    def _get_hovered_interactable(self) -> Interactable | None:
        mouse_pos = pygame.mouse.get_pos()
        for obj in self.interactables:
            if isinstance(obj, Interactable) and obj.rect.collidepoint(mouse_pos):
                return obj
        return None

    def _check_interaction(self) -> None:
        nearby = self._get_nearby_interactable()
        if nearby is not None:
            self._trigger_interaction(nearby)

    def _trigger_interaction(self, interactable: Interactable) -> None:
        """Troca para a cena do objeto; mesas passam antes pelo diálogo de apresentação.

        Nas mesas, o `previous_state` da cena de truco será `CUTSCENE`; por isso o
        contexto leva `source`, para a partida voltar ao mapa com `change_scene`.
        """
        context: SceneContext = {
            'event_id': interactable.event_id,
            'source': SceneState.BAR_MAP.value,
        }
        if interactable.target_state is SceneState.TRUCO:
            context['table_id'] = interactable.event_id
        elif interactable.target_state is SceneState.CUTSCENE:
            context['dialogue_id'] = 'introducao'

        dialogue_id = TABLE_DIALOGUES.get(interactable.event_id)
        if dialogue_id is None:
            self.manager.change_scene(interactable.target_state, context=context)
            return

        self.manager.change_scene(
            SceneState.CUTSCENE,
            context={
                'dialogue_id': dialogue_id,
                'next_state': interactable.target_state,
                'next_context': context,
            },
        )

    def update(self, dt: float) -> None:
        """Atualiza o estado da cena a cada frame.

        Args:
            dt: Tempo decorrido desde o último frame, em segundos.
        """
        if self.player is not None:
            self.player.update(dt, self.walls)

    def draw(self, surface: pygame.Surface) -> None:
        """Renderiza o chão, sprites, rótulos e aviso de interação.

        Args:
            surface: Superfície principal onde a cena será desenhada.
        """
        surface.blit(self.floor, (0, 0))
        self.all_sprites.draw(surface)

        nearby = self._get_nearby_interactable()
        hovered = self._get_hovered_interactable()
        highlighted = nearby if nearby is not None else hovered

        # desenha rótulos e contorno de destaque nos objetos interativos
        for obj in self.interactables:
            if isinstance(obj, Interactable):
                if obj is highlighted:
                    pygame.draw.rect(surface, COLOR_TEXT_PROMPT, obj.rect.inflate(6, 6), 3)
                display_name = INTERACTION_LABELS.get(obj.event_id, obj.event_id)
                self._draw_text(
                    surface,
                    display_name,
                    COLOR_TEXT,
                    center=(obj.rect.centerx, obj.rect.top - 12),
                )

        # mostra aviso na tela ao se aproximar ou apontar o mouse para um interativo
        if nearby is not None:
            nearby_name = INTERACTION_LABELS.get(nearby.event_id, nearby.event_id)
            self._draw_text(
                surface,
                f'Pressione [E] para interagir ({nearby_name})',
                COLOR_TEXT_PROMPT,
                topleft=(20, 688),
            )
        elif hovered is not None:
            hovered_name = INTERACTION_LABELS.get(hovered.event_id, hovered.event_id)
            self._draw_text(
                surface,
                f'Aproxime-se e pressione [E] para interagir ({hovered_name})',
                COLOR_TEXT_PROMPT,
                topleft=(20, 688),
            )
