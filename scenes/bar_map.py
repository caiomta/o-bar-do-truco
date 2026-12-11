"""Cena principal de exploração, progressão por moedas e controles do Bar do Truco."""

from __future__ import annotations

import pygame

from core.settings import PLAYER_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH, TILE_SIZE
from data.items import PRELIMINARY_TABLES
from scenes.manager import Scene, SceneContext, SceneManager, SceneState
from ui.assets_loader import AssetLoader
from ui.inventory_overlay import InventoryOverlay
from ui.pixel_art import COIN_BY_TABLE
from ui.theme import (
    COLOR_BOSS,
    COLOR_BOSS_LOCKED,
    COLOR_COUNTER,
    COLOR_ERROR,
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_HUD_BUTTON,
    COLOR_HUD_BUTTON_HOVER,
    COLOR_NPC,
    COLOR_OUTSIDE_MAP,
    COLOR_PLAYER,
    COLOR_SHADOW,
    COLOR_SUCCESS,
    COLOR_TABLE,
    COLOR_TABLE_DEFEATED,
    COLOR_TEXT,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_MUTED,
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
    'W........P....V....W',  # P = Gartô Baleno (Player) | V = cordão VIP (some com 3/3)
    'W.............V....W',
    'W..3..........W....W',
    'W.............W....W',
    'W......N......W....W',  # N = NPC bêbado
    'WWWWWWWWWWWWWWWWWWWW',
]

INTERACTION_MARGIN = 12
TARGET_REACHED_THRESHOLD = 6.0
FEEDBACK_DURATION = 2.5
REQUIRED_BOSS_COINS = len(PRELIMINARY_TABLES)

HUD_BAR_HEIGHT = TILE_SIZE

# sala VIP do Boss, em tiles (colunas 15-18, linhas 1-9): piso com tapete
_VIP_ROOM_TILES = pygame.Rect(15, 1, 4, 9)
VIP_ROPE_CELL = 'V'
HUD_MARGIN_X = 20
HUD_COIN_SIZE = 28
HUD_COIN_GAP = 4
HUD_PENDING_COIN_ALPHA = 90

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
    VIP_ROPE_CELL: 'vip_rope',
}
INVENTORY_BUTTON_RECT = pygame.Rect(SCREEN_WIDTH - 180, 12, 160, 40)

INTERACTION_TARGETS: dict[str, SceneState] = {
    'mesa_1': SceneState.TRUCO,
    'mesa_2': SceneState.TRUCO,
    'mesa_3': SceneState.TRUCO,
    'boss_ovudo': SceneState.TRUCO,
    'npc_bebado': SceneState.CUTSCENE,
    'vip_rope': SceneState.CUTSCENE,
}

INTERACTION_LABELS: dict[str, str] = {
    'mesa_1': 'Mesa 1',
    'mesa_2': 'Mesa 2',
    'mesa_3': 'Mesa 3',
    'boss_ovudo': 'Sr. Ovudo Dumpty',
    'npc_bebado': 'NPC Bêbado',
    'vip_rope': 'Sala VIP',
}

# roteiro (`data/dialogues/<id>.json`) exibido antes da partida de cada mesa.
# Ao fim da partida, a cena de truco pode mostrar `<id>_vitoria` ou `<id>_derrota`.
TABLE_DIALOGUES: dict[str, str] = {
    'mesa_1': 'mesa_1',
    'mesa_2': 'mesa_2',
    'mesa_3': 'mesa_3',
    'boss_ovudo': 'desafio_final',
}

TABLE_NUMBERS: dict[str, int] = {
    'mesa_1': 1,
    'mesa_2': 2,
    'mesa_3': 3,
}

# objetos que ficam trancados (abrem `boss_bloqueado`) até o jogador ter 3/3 moedas
VIP_LOCKED_EVENTS: frozenset[str] = frozenset({'boss_ovudo', 'vip_rope'})

COLLECTIBLE_HUD_SPECS: tuple[tuple[str, str], ...] = (
    ('xray_glasses', 'Óculos (Revelação)'),
    ('house_cachaca', 'Cachaça (Truco)'),
    ('marked_deck', 'Baralho (Vira)'),
)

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
        self.base_color: tuple[int, int, int] = color
        self._current_color: tuple[int, int, int] = color
        self.event_id: str = event_id
        self.target_state: SceneState = target_state
        self.sprite_image: pygame.Surface | None = None

    def set_sprite(self, image: pygame.Surface) -> None:
        """Usa uma arte no lugar do retângulo colorido.

        Args:
            image: Sprite do objeto, já no tamanho do `rect`.
        """
        self.sprite_image = image
        self.image = image.copy()
        self._current_color = self.base_color

    def set_color(self, color: tuple[int, int, int]) -> None:
        """Atualiza a cor do objeto caso ela tenha mudado.

        Cor de status (mesa vencida, Boss trancado) pinta o objeto de cor sólida,
        como na #48; de volta à cor base, a arte (sprite) reaparece.

        Args:
            color: Nova cor RGB para o objeto interativo.
        """
        if color == self._current_color:
            return
        self._current_color = color
        if self.sprite_image is not None and color == self.base_color:
            self.image = self.sprite_image.copy()
        else:
            self.image.fill(color)


class Player(pygame.sprite.Sprite):
    """Protagonista Gartô Baleno com movimentação híbrida (teclado e mouse)."""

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
        self.move_target: pygame.math.Vector2 | None = None

    def set_move_target(self, target: tuple[int, int]) -> None:
        """Define um destino em pixels para movimentação por clique do mouse.

        Args:
            target: Coordenadas `(x, y)` do ponto clicado na tela.
        """
        self.move_target = pygame.math.Vector2(target)

    def clear_move_target(self) -> None:
        """Cancela o destino atual de movimentação por mouse."""
        self.move_target = None

    def update(self, dt: float, walls: pygame.sprite.Group) -> None:
        """Atualiza a movimentação do jogador por teclado ou mouse e resolve colisões.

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

        if direction.length() > 0:
            self.clear_move_target()
            direction = direction.normalize()
        elif self.move_target is not None:
            current_center = pygame.math.Vector2(self.rect.center)
            delta = self.move_target - current_center
            if delta.length() <= TARGET_REACHED_THRESHOLD:
                self.clear_move_target()
            else:
                direction = delta.normalize()

        # movimentação e colisão no eixo X
        prev_x = self.rect.x
        self.pos.x += direction.x * self.speed * dt
        self.rect.x = round(self.pos.x)
        hit_x = False
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                hit_x = True
                if direction.x > 0:
                    self.rect.right = wall.rect.left
                elif direction.x < 0:
                    self.rect.left = wall.rect.right
                self.pos.x = float(self.rect.x)

        # movimentação e colisão no eixo Y
        prev_y = self.rect.y
        self.pos.y += direction.y * self.speed * dt
        self.rect.y = round(self.pos.y)
        hit_y = False
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                hit_y = True
                if direction.y > 0:
                    self.rect.bottom = wall.rect.top
                elif direction.y < 0:
                    self.rect.top = wall.rect.bottom
                self.pos.y = float(self.rect.y)

        # cancela destino do mouse se ficou bloqueado por obstáculo
        if self.move_target is not None and (hit_x or hit_y):
            if self.rect.x == prev_x and self.rect.y == prev_y:
                self.clear_move_target()


class BarMapScene(Scene):
    """Cena principal de exploração, progressão por moedas e controles do bar."""

    def __init__(self, manager: SceneManager) -> None:
        """Inicializa grupos de sprites, fontes, HUD e constrói o layout do bar.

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
        self.vip_rope: Interactable | None = None
        self._spawn_center: tuple[int, int] | None = None
        self.pending_interactable: Interactable | None = None
        self.last_context: SceneContext = {}
        self.feedback_message: str = ''
        self.feedback_color: tuple[int, int, int] = COLOR_ERROR
        self.feedback_timer: float = 0.0
        self.inventory_button_rect: pygame.Rect = INVENTORY_BUTTON_RECT.copy()
        self.font = pygame.font.SysFont('arial', 16, bold=True)
        self.hud_font = pygame.font.SysFont('arial', 18, bold=True)
        self.hud_items_font = pygame.font.SysFont('arial', 15, bold=True)
        self.assets = AssetLoader()
        self.coin_icons = self._build_coin_icons()
        self.inventory_overlay = InventoryOverlay(self.game_state, assets=self.assets)
        self.floor = self._build_floor()
        self._build_map()
        self._sync_interactable_visuals()

    def _build_coin_icons(self) -> dict[int, tuple[pygame.Surface, pygame.Surface]]:
        """Prepara, por mesa, o ícone da moeda conquistada e a versão apagada (pendente)."""
        size = (HUD_COIN_SIZE, HUD_COIN_SIZE)
        icons: dict[int, tuple[pygame.Surface, pygame.Surface]] = {}
        for table in PRELIMINARY_TABLES:
            earned = self.assets.item_icon(COIN_BY_TABLE[table], size)
            pending = pygame.transform.grayscale(earned)
            pending.set_alpha(HUD_PENDING_COIN_ALPHA)
            icons[table] = (earned, pending)
        return icons

    def _draw_coin_icons(self, surface: pygame.Surface) -> int:
        """Desenha as moedas das mesas na HUD e devolve o `x` onde elas terminam."""
        x = HUD_MARGIN_X
        y = (HUD_BAR_HEIGHT - HUD_COIN_SIZE) // 2
        for table in PRELIMINARY_TABLES:
            earned, pending = self.coin_icons[table]
            is_earned = self.game_state.is_table_defeated(table)
            surface.blit(earned if is_earned else pending, (x, y))
            x += HUD_COIN_SIZE + HUD_COIN_GAP
        return x

    def _build_floor(self) -> pygame.Surface:
        floor = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        floor.fill(COLOR_OUTSIDE_MAP)
        tile = self.assets.sprite('floor', (TILE_SIZE, TILE_SIZE))
        for y in range(0, len(BAR_LAYOUT) * TILE_SIZE, TILE_SIZE):
            for x in range(0, len(BAR_LAYOUT[0]) * TILE_SIZE, TILE_SIZE):
                floor.blit(tile, (x, y))

        carpet = self.assets.sprite('vip_carpet', (TILE_SIZE, TILE_SIZE))
        for row in range(_VIP_ROOM_TILES.top, _VIP_ROOM_TILES.bottom):
            for col in range(_VIP_ROOM_TILES.left, _VIP_ROOM_TILES.right):
                floor.blit(carpet, (col * TILE_SIZE, row * TILE_SIZE))
        return floor

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        color: tuple[int, int, int],
        **anchor: tuple[int, int],
    ) -> None:
        label = self.font.render(text, True, color)
        shadow = self.font.render(text, True, COLOR_SHADOW)
        rect = label.get_rect(**anchor)
        surface.blit(shadow, rect.move(2, 2))
        surface.blit(label, rect)

    def _sprite_for(self, cell: str, size: tuple[int, int]) -> pygame.Surface:
        return self.assets.sprite(_CELL_SPRITES[cell], size)

    def _build_map(self) -> None:
        rope_tiles: list[pygame.Rect] = []
        for row_idx, row in enumerate(BAR_LAYOUT):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE

                if cell in _OBSTACLE_COLORS:
                    obstacle = Obstacle(x, y, TILE_SIZE, TILE_SIZE, _OBSTACLE_COLORS[cell])
                    obstacle.image = self._sprite_for(cell, obstacle.rect.size)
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
                    obj.set_sprite(self._sprite_for(cell, obj.rect.size))
                    self.walls.add(obj)
                    self.interactables.add(obj)
                    self.all_sprites.add(obj)
                elif cell == 'P':
                    self._spawn_center = (x + TILE_SIZE // 2, y + TILE_SIZE // 2)
                    self.player = Player(x, y)
                    self.player.image = self._sprite_for(cell, self.player.rect.size)
                    self.all_sprites.add(self.player)
                elif cell == VIP_ROPE_CELL:
                    rope_tiles.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))

        if rope_tiles:
            self.vip_rope = self._build_vip_rope(rope_tiles)

    def _build_vip_rope(self, tiles: list[pygame.Rect]) -> Interactable:
        """Cria o cordão VIP como um único objeto sólido cobrindo toda a passagem."""
        area = tiles[0].unionall(tiles[1:])
        rope = Interactable(
            area.x,
            area.y,
            area.width,
            area.height,
            COLOR_BOSS_LOCKED,
            'vip_rope',
            INTERACTION_TARGETS['vip_rope'],
        )
        # um único sprite atravessado, fechando a passagem de ponta a ponta
        rope.set_sprite(self._sprite_for(VIP_ROPE_CELL, area.size))
        return rope

    def _get_table_number(self, event_id: str) -> int | None:
        return TABLE_NUMBERS.get(event_id)

    def _is_table_defeated(self, event_id: str) -> bool:
        table_number = self._get_table_number(event_id)
        if table_number is None:
            return False
        return self.game_state.is_table_defeated(table_number)

    def _is_vip_locked(self, event_id: str) -> bool:
        return event_id in VIP_LOCKED_EVENTS and not self.game_state.is_boss_unlocked

    def _sync_vip_rope(self) -> None:
        """Mostra o cordão (sólido) com menos de 3 moedas e o libera com 3/3.

        Volta a aparecer se o estado for reiniciado (Jogar Novamente).
        """
        if self.vip_rope is None:
            return
        if self.game_state.is_boss_unlocked:
            if self.vip_rope.alive():
                self.vip_rope.kill()
                if self.pending_interactable is self.vip_rope:
                    self.pending_interactable = None
        elif not self.vip_rope.alive():
            self.walls.add(self.vip_rope)
            self.interactables.add(self.vip_rope)
            self.all_sprites.add(self.vip_rope)

    def _sync_interactable_visuals(self) -> None:
        self._sync_vip_rope()
        for obj in self.interactables:
            if not isinstance(obj, Interactable):
                continue
            if self._is_table_defeated(obj.event_id):
                obj.set_color(COLOR_TABLE_DEFEATED)
            elif obj.event_id == 'boss_ovudo' and not self.game_state.is_boss_unlocked:
                obj.set_color(COLOR_BOSS_LOCKED)
            else:
                obj.set_color(obj.base_color)

    def reset(self) -> None:
        """Restaura spawn inicial do jogador, interações pendentes e feedback visual."""
        self.pending_interactable = None
        self.last_context = {}
        self.feedback_message = ''
        self.feedback_color = COLOR_ERROR
        self.feedback_timer = 0.0
        self.inventory_overlay.close()

        if self.player is not None and self._spawn_center is not None:
            self.player.rect.center = self._spawn_center
            self.player.pos = pygame.math.Vector2(self.player.rect.topleft)
            self.player.clear_move_target()

        self._sync_interactable_visuals()

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Registra o contexto recebido e sincroniza vitórias retornadas de mesas.

        Args:
            context: Dados opcionais da transição recebidos pelo gerenciador.
        """
        self.inventory_overlay.close()
        self.last_context = dict(context) if context is not None else {}
        won = self.last_context.get('won') is True
        raw_table_id = self.last_context.get('table_id') or self.last_context.get('event_id')

        if won and isinstance(raw_table_id, str):
            table_number = self._get_table_number(raw_table_id)
            if table_number is not None and not self.game_state.is_table_defeated(table_number):
                reward = self.game_state.record_table_victory(table_number)
                table_label = INTERACTION_LABELS.get(raw_table_id, raw_table_id)
                reward_suffix = f' (+{reward.name})' if reward is not None else ''
                self._set_feedback(
                    f'Vitória na {table_label}! Moedas: '
                    f'{self.game_state.coins}/{REQUIRED_BOSS_COINS}{reward_suffix}',
                    is_error=False,
                )

        self._sync_interactable_visuals()

    def on_exit(self) -> None:
        """Executa limpeza leve ao sair da cena preservando a posição do jogador."""
        self.pending_interactable = None
        self.inventory_overlay.close()
        if self.player is not None:
            self.player.clear_move_target()

    def handle_events(self, events: list[pygame.event.Event]) -> None:
        """Processa eventos do overlay de inventário, teclado (E/Enter/I) e mouse.

        Args:
            events: Lista de eventos coletados pelo loop principal do Pygame.
        """
        for event in events:
            if self.inventory_overlay.handle_event(event, allow_items=False):
                if self.inventory_overlay.is_open:
                    self._cancel_pending_movement()
                continue
            if event.type == pygame.KEYDOWN:
                if event.key in {pygame.K_e, pygame.K_RETURN, pygame.K_KP_ENTER}:
                    self._check_interaction()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.inventory_button_rect.collidepoint(event.pos):
                    self._open_inventory()
                elif event.pos[1] >= HUD_BAR_HEIGHT:
                    self._handle_mouse_click(event.pos)

    def _cancel_pending_movement(self) -> None:
        self.pending_interactable = None
        if self.player is not None:
            self.player.clear_move_target()

    def _open_inventory(self) -> None:
        self._cancel_pending_movement()
        self.inventory_overlay.open()

    def _handle_mouse_click(self, mouse_pos: tuple[int, int]) -> None:
        if self.player is None:
            return

        clicked_obj = self._get_interactable_at(mouse_pos)
        if clicked_obj is not None:
            if self._is_near_interactable(clicked_obj):
                self.player.clear_move_target()
                self.pending_interactable = None
                self._trigger_interaction(clicked_obj)
            else:
                self.pending_interactable = clicked_obj
                self.player.set_move_target(clicked_obj.rect.center)
        else:
            self.pending_interactable = None
            self.player.set_move_target(mouse_pos)

    def _get_interactable_at(self, pos: tuple[int, int]) -> Interactable | None:
        for obj in self.interactables:
            if isinstance(obj, Interactable) and obj.rect.collidepoint(pos):
                return obj
        return None

    def _is_near_interactable(self, interactable: Interactable) -> bool:
        if self.player is None:
            return False
        interaction_area = self.player.rect.inflate(
            INTERACTION_MARGIN * 2,
            INTERACTION_MARGIN * 2,
        )
        return interaction_area.colliderect(interactable.rect)

    def _get_nearby_interactable(self) -> Interactable | None:
        if self.player is None:
            return None

        candidates: list[Interactable] = [
            obj
            for obj in self.interactables
            if isinstance(obj, Interactable) and self._is_near_interactable(obj)
        ]
        if not candidates:
            return None

        px, py = self.player.rect.center
        return min(
            candidates,
            key=lambda obj: (obj.rect.centerx - px) ** 2 + (obj.rect.centery - py) ** 2,
        )

    def _get_hovered_interactable(self) -> Interactable | None:
        return self._get_interactable_at(pygame.mouse.get_pos())

    def _set_feedback(self, message: str, *, is_error: bool = True) -> None:
        self.feedback_message = message
        self.feedback_color = COLOR_ERROR if is_error else COLOR_SUCCESS
        self.feedback_timer = FEEDBACK_DURATION

    def _check_interaction(self) -> None:
        nearby = self._get_nearby_interactable()
        if nearby is not None:
            self._trigger_interaction(nearby)

    def _trigger_interaction(self, interactable: Interactable) -> None:
        if self._is_table_defeated(interactable.event_id):
            table_label = INTERACTION_LABELS.get(interactable.event_id, interactable.event_id)
            self._set_feedback(f'{table_label} já foi vencida! Escolha outra mesa.', is_error=True)
            return

        if self._is_vip_locked(interactable.event_id):
            self.manager.change_scene(
                SceneState.CUTSCENE, context={'dialogue_id': 'boss_bloqueado'}
            )
            return

        context: SceneContext = {
            'event_id': interactable.event_id,
            'source': SceneState.BAR_MAP.value,
            'coins': self.game_state.coins,
            'defeated_tables': sorted(self.game_state.defeated_tables),
        }
        if interactable.target_state is SceneState.TRUCO:
            context['table_id'] = interactable.event_id
            table_number = self._get_table_number(interactable.event_id)
            # o Boss não é mesa preliminar: `None` evita manter o número da última mesa.
            self.game_state.current_table = table_number
            if table_number is not None:
                context['table_number'] = table_number
        elif interactable.target_state is SceneState.CUTSCENE:
            context['dialogue_id'] = 'npc_bebado'

        dialogue_id = TABLE_DIALOGUES.get(interactable.event_id)
        if dialogue_id is None:
            self.manager.change_scene(interactable.target_state, context=context)
            return

        # mesas passam antes pelo diálogo de apresentação; o contexto da partida segue
        # em `next_context`. A cena de truco deve voltar ao mapa com `change_scene`,
        # pois o `previous_state` dela será `CUTSCENE`.
        self.manager.change_scene(
            SceneState.CUTSCENE,
            context={
                'dialogue_id': dialogue_id,
                'next_state': interactable.target_state,
                'next_context': context,
            },
        )

    def _format_collectibles_hud(self) -> str:
        parts: list[str] = []
        for item_id, label in COLLECTIBLE_HUD_SPECS:
            count = 1 if self.game_state.inventory.get_item(item_id) is not None else 0
            parts.append(f'{label}: {count}/1')
        return ' | '.join(parts)

    def _draw_top_hud(self, surface: pygame.Surface) -> None:
        hud_bar = pygame.Rect(0, 0, SCREEN_WIDTH, HUD_BAR_HEIGHT)
        pygame.draw.rect(surface, COLOR_HUD_BG, hud_bar)
        pygame.draw.line(
            surface,
            COLOR_HUD_BORDER,
            (0, HUD_BAR_HEIGHT - 1),
            (SCREEN_WIDTH, HUD_BAR_HEIGHT - 1),
            2,
        )

        # Progresso de moedas (esquerda): ícones de bronze, prata e ouro + contador
        coins_x = self._draw_coin_icons(surface) + HUD_COIN_GAP * 2
        coins_text = f'Moedas: {self.game_state.coins}/{REQUIRED_BOSS_COINS}'
        if self.game_state.is_boss_unlocked:
            coins_text += ' (Boss Liberado!)'
        hud_color = COLOR_TEXT_HIGHLIGHT if self.game_state.is_boss_unlocked else COLOR_TEXT
        hud_shadow = self.hud_font.render(coins_text, True, COLOR_SHADOW)
        hud_surface = self.hud_font.render(coins_text, True, hud_color)
        coins_y = (HUD_BAR_HEIGHT - hud_surface.get_height()) // 2
        surface.blit(hud_shadow, (coins_x + 2, coins_y + 2))
        surface.blit(hud_surface, (coins_x, coins_y))

        # Contador de coletáveis por tipo (centro)
        items_text = self._format_collectibles_hud()
        items_surface = self.hud_items_font.render(items_text, True, COLOR_TEXT_MUTED)
        center_area_left = 300
        center_area_right = self.inventory_button_rect.left - 16
        items_rect = items_surface.get_rect(
            center=((center_area_left + center_area_right) // 2, HUD_BAR_HEIGHT // 2),
        )
        surface.blit(items_surface, items_rect)

        # Botão clicável [I] Inventário (direita)
        mouse_pos = pygame.mouse.get_pos()
        is_btn_hovered = self.inventory_button_rect.collidepoint(mouse_pos)
        btn_color = COLOR_HUD_BUTTON_HOVER if is_btn_hovered else COLOR_HUD_BUTTON
        pygame.draw.rect(surface, btn_color, self.inventory_button_rect, border_radius=6)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, self.inventory_button_rect, 2, border_radius=6)
        btn_label = self.font.render('[I] Inventário', True, COLOR_TEXT)
        btn_label_rect = btn_label.get_rect(center=self.inventory_button_rect.center)
        surface.blit(btn_label, btn_label_rect)

    def update(self, dt: float) -> None:
        """Atualiza movimentação, interação pendente por mouse e temporizadores.

        Args:
            dt: Tempo decorrido desde o último frame, em segundos.
        """
        if self.feedback_timer > 0:
            self.feedback_timer = max(0.0, self.feedback_timer - dt)
            if self.feedback_timer == 0.0:
                self.feedback_message = ''

        if self.inventory_overlay.is_open:
            return

        if self.player is not None:
            self.player.update(dt, self.walls)

            if self.pending_interactable is not None:
                if self._is_near_interactable(self.pending_interactable):
                    target = self.pending_interactable
                    self.pending_interactable = None
                    self.player.clear_move_target()
                    self._trigger_interaction(target)
                elif self.player.move_target is None:
                    self.pending_interactable = None

    def draw(self, surface: pygame.Surface) -> None:
        """Renderiza o bar, HUD de moedas/coletáveis, avisos e o modal de inventário.

        Args:
            surface: Superfície principal onde a cena será desenhada.
        """
        self._sync_interactable_visuals()
        surface.blit(self.floor, (0, 0))
        self.all_sprites.draw(surface)

        nearby = self._get_nearby_interactable()
        hovered = self._get_hovered_interactable()
        highlighted = nearby if nearby is not None else hovered

        # desenha marcador de destino do clique do mouse
        if self.player is not None and self.player.move_target is not None:
            tx = round(self.player.move_target.x)
            ty = round(self.player.move_target.y)
            pygame.draw.circle(surface, COLOR_TEXT, (tx, ty), 6, 2)

        # desenha rótulos, status e contorno de destaque nos objetos interativos
        for obj in self.interactables:
            if isinstance(obj, Interactable):
                is_boss_locked = self._is_vip_locked(obj.event_id)
                is_defeated = self._is_table_defeated(obj.event_id)

                if obj is highlighted:
                    if is_boss_locked:
                        border_color = COLOR_ERROR
                    elif is_defeated:
                        border_color = COLOR_TEXT_MUTED
                    else:
                        border_color = COLOR_TEXT_PROMPT
                    pygame.draw.rect(surface, border_color, obj.rect.inflate(6, 6), 3)

                display_name = INTERACTION_LABELS.get(obj.event_id, obj.event_id)
                suffix = ' [VENCIDA]' if is_defeated else (' [TRANCADO]' if is_boss_locked else '')
                self._draw_text(
                    surface,
                    f'{display_name}{suffix}',
                    COLOR_TEXT,
                    center=(obj.rect.centerx, obj.rect.top - 12),
                )

        self._draw_top_hud(surface)

        # exibe feedback de bloqueio/vitória ou instrução de interação no rodapé
        if self.feedback_message:
            self._draw_text(surface, self.feedback_message, self.feedback_color, topleft=(20, 688))
        elif nearby is not None:
            nearby_name = INTERACTION_LABELS.get(nearby.event_id, nearby.event_id)
            if self._is_vip_locked(nearby.event_id):
                prompt_text = (
                    f'{nearby_name} trancado ({self.game_state.coins}/{REQUIRED_BOSS_COINS} '
                    'moedas) - Pressione [E/Enter] ou clique'
                )
                prompt_color = COLOR_ERROR
            elif self._is_table_defeated(nearby.event_id):
                prompt_text = f'{nearby_name} já foi vencida'
                prompt_color = COLOR_TEXT_MUTED
            else:
                prompt_text = f'Pressione [E/Enter] ou clique para interagir ({nearby_name})'
                prompt_color = COLOR_TEXT_PROMPT
            self._draw_text(surface, prompt_text, prompt_color, topleft=(20, 688))
        elif hovered is not None:
            hovered_name = INTERACTION_LABELS.get(hovered.event_id, hovered.event_id)
            if self._is_vip_locked(hovered.event_id):
                hint_color = COLOR_ERROR
            elif self._is_table_defeated(hovered.event_id):
                hint_color = COLOR_TEXT_MUTED
            else:
                hint_color = COLOR_TEXT_PROMPT
            self._draw_text(
                surface,
                f'Clique ou aproxime-se e pressione [E/Enter] ({hovered_name})',
                hint_color,
                topleft=(20, 688),
            )

        self.inventory_overlay.draw(surface)
