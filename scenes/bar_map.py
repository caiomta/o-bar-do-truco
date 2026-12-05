# scenes/bar_map.py
import pygame

from core.setting import (
    COLOR_BOSS,
    COLOR_COUNTER,
    COLOR_FLOOR,
    COLOR_NPC,
    COLOR_PLAYER,
    COLOR_TABLE,
    COLOR_WALL,
    PLAYER_SPEED,
    TILE_SIZE,
)

# estratégia escolhida: mapa via matriz/grid (20x11 tiles de 64px)
BAR_LAYOUT = [
    "WWWWWWWWWWWWWWWWWWWW",
    "W..BBBBBBBB........W",  # B = Balcão
    "W..................W",
    "W..1.......2.......W",  # 1, 2, 3 = Mesas de Truco
    "W..................W",
    "W........P.........W",  # P = Gartô Baleno (Player)
    "W..................W",
    "W..3.......O.......W",  # O = Sr. Ovudo Dumpty (Boss)
    "W..................W",
    "W......N...........W",  # N = NPC bêbado
    "WWWWWWWWWWWWWWWWWWWW",
]


class Obstacle(pygame.sprite.Sprite):
    # representa paredes e objetos sólidos do bar.

    def __init__(self, x: int, y: int, width: int, height: int, color: tuple):
        super().__init__()
        self.image = pygame.Surface((width, height))
        self.image.fill(color)
        self.rect = self.image.get_rect(topleft=(x, y))


class Interactable(Obstacle):
    # objeto sólido que também dispara um evento ao interagir

    def __init__(
        self, x: int, y: int, width: int, height: int, color: tuple, event_id: str
    ):
        super().__init__(x, y, width, height, color)
        self.event_id = event_id


class Player(pygame.sprite.Sprite):
    # protagonista Gartô Baleno com movimentação WASD/Setas e colisão

    def __init__(self, x: int, y: int):
        super().__init__()
        self.image = pygame.Surface((48, 48))
        self.image.fill(COLOR_PLAYER)
        self.rect = self.image.get_rect(
            center=(x + TILE_SIZE // 2, y + TILE_SIZE // 2)
        )
        self.pos = pygame.math.Vector2(self.rect.topleft)
        self.speed = PLAYER_SPEED

    def update(self, dt: float, walls: pygame.sprite.Group):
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
                self.pos.x = self.rect.x

        # movimentação e colisão no eixo Y
        self.pos.y += direction.y * self.speed * dt
        self.rect.y = round(self.pos.y)
        for wall in walls:
            if self.rect.colliderect(wall.rect):
                if direction.y > 0:
                    self.rect.bottom = wall.rect.top
                elif direction.y < 0:
                    self.rect.top = wall.rect.bottom
                self.pos.y = self.rect.y


class BarMapScene:
    # cena principal de exploração do Bar do Truco.

    def __init__(self, scene_manager=None):
        self.scene_manager = scene_manager
        self.walls = pygame.sprite.Group()
        self.interactables = pygame.sprite.Group()
        self.all_sprites = pygame.sprite.Group()
        self.player = None
        self.font = pygame.font.SysFont("arial", 16, bold=True)
        self._build_map()

    def _build_map(self):
        for row_idx, row in enumerate(BAR_LAYOUT):
            for col_idx, cell in enumerate(row):
                x = col_idx * TILE_SIZE
                y = row_idx * TILE_SIZE

                if cell == "W":
                    wall = Obstacle(x, y, TILE_SIZE, TILE_SIZE, COLOR_WALL)
                    self.walls.add(wall)
                    self.all_sprites.add(wall)

                elif cell == "B":
                    counter = Obstacle(x, y, TILE_SIZE, TILE_SIZE, COLOR_COUNTER)
                    self.walls.add(counter)
                    self.all_sprites.add(counter)

                elif cell in ("1", "2", "3"):
                    table = Interactable(
                        x, y, TILE_SIZE, TILE_SIZE, COLOR_TABLE, f"mesa_{cell}"
                    )
                    self.walls.add(table)
                    self.interactables.add(table)
                    self.all_sprites.add(table)

                elif cell == "O":
                    boss = Interactable(
                        x, y, TILE_SIZE, TILE_SIZE, COLOR_BOSS, "boss_ovudo"
                    )
                    self.walls.add(boss)
                    self.interactables.add(boss)
                    self.all_sprites.add(boss)

                elif cell == "N":
                    npc = Interactable(
                        x, y, TILE_SIZE, TILE_SIZE, COLOR_NPC, "npc_bebado"
                    )
                    self.walls.add(npc)
                    self.interactables.add(npc)
                    self.all_sprites.add(npc)

                elif cell == "P":
                    self.player = Player(x, y)
                    self.all_sprites.add(self.player)

    def handle_events(self, events: list):
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                self._check_interaction()

    def _get_nearby_interactable(self):
        if not self.player:
            return None

        interaction_area = self.player.rect.inflate(24, 24)
        for obj in self.interactables:
            if interaction_area.colliderect(obj.rect):
                return obj
        return None

    def _check_interaction(self):
        nearby = self._get_nearby_interactable()
        if nearby:
            self._emit_event(nearby.event_id)

    def _emit_event(self, event_id: str):
        print(f"[BarMapScene] Evento emitido: {event_id}")
        if self.scene_manager:
            if hasattr(self.scene_manager, "on_map_event"):
                self.scene_manager.on_map_event(event_id)
            elif hasattr(self.scene_manager, "trigger_event"):
                self.scene_manager.trigger_event(event_id)

    def update(self, dt: float = 0.016):
        if self.player:
            self.player.update(dt, self.walls)

    def draw(self, screen: pygame.Surface):
        screen.fill(COLOR_FLOOR)
        self.all_sprites.draw(screen)

        # desenha rótulos sobre os objetos interativos
        for obj in self.interactables:
            label = self.font.render(obj.event_id, True, (255, 255, 255))
            label_rect = label.get_rect(center=(obj.rect.centerx, obj.rect.top - 12))
            screen.blit(label, label_rect)

        # mostra aviso na tela quando o Gartô está perto de algo interativo
        nearby = self._get_nearby_interactable()
        if nearby:
            prompt = self.font.render(
                f"Pressione [E] para interagir ({nearby.event_id})", True, (255, 255, 0)
            )
            screen.blit(prompt, (20, 688))