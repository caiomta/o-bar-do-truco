"""Constantes e configurações globais de O Bar do Truco."""

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = 'O Bar do Truco'

# grid do mapa (20 colunas x 11 linhas com tiles de 64px = 1280x704)
TILE_SIZE = 64

# velocidade do protagonista em pixels por segundo (para uso com dt)
PLAYER_SPEED = 300

# cores temporárias para o protótipo, ainda não ta definido
COLOR_FLOOR = (45, 32, 25)  # Chão do bar
COLOR_WALL = (90, 90, 90)  # Paredes
COLOR_COUNTER = (139, 69, 19)  # Balcão
COLOR_TABLE = (34, 139, 34)  # Mesas de truco
COLOR_BOSS = (255, 215, 0)  # Sr. Ovudo Dumpty
COLOR_NPC = (180, 100, 200)  # NPCs bêbados
COLOR_PLAYER = (50, 150, 255)  # Bartô Galeno
