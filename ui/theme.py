"""Paleta de cores e constantes visuais de O Bar do Truco."""

type ColorRGB = tuple[int, int, int]
type ColorRGBA = tuple[int, int, int, int]

# Cores do mapa do bar (protótipo)
COLOR_FLOOR: ColorRGB = (45, 32, 25)
COLOR_WALL: ColorRGB = (90, 90, 90)
COLOR_COUNTER: ColorRGB = (139, 69, 19)
COLOR_TABLE: ColorRGB = (34, 139, 34)
COLOR_TABLE_DEFEATED: ColorRGB = (70, 105, 85)
COLOR_BOSS: ColorRGB = (255, 215, 0)
COLOR_BOSS_LOCKED: ColorRGB = (150, 95, 70)
COLOR_NPC: ColorRGB = (180, 100, 200)
COLOR_PLAYER: ColorRGB = (50, 150, 255)
COLOR_OUTSIDE_MAP: ColorRGB = (20, 16, 14)  # faixa fora da grade do mapa

# Cores de interface e texto
COLOR_TEXT: ColorRGB = (255, 255, 255)
COLOR_TEXT_HIGHLIGHT: ColorRGB = (255, 215, 0)
COLOR_TEXT_PROMPT: ColorRGB = (255, 255, 0)
COLOR_TEXT_MUTED: ColorRGB = (220, 220, 220)
COLOR_TEXT_HINT: ColorRGB = (160, 220, 160)
COLOR_SHADOW: ColorRGB = (0, 0, 0)
COLOR_ERROR: ColorRGB = (255, 110, 110)
COLOR_SUCCESS: ColorRGB = (140, 235, 140)
COLOR_HUD_BG: ColorRGB = (28, 22, 20)
COLOR_HUD_BORDER: ColorRGB = (180, 145, 85)
COLOR_HUD_BUTTON: ColorRGB = (60, 46, 38)
COLOR_HUD_BUTTON_HOVER: ColorRGB = (90, 70, 56)
COLOR_PLACEHOLDER_BG: ColorRGB = (30, 30, 40)

# Cores da cena de diálogo (scenes/dialogue.py)
COLOR_DIALOGUE_BG: ColorRGB = (20, 16, 14)
COLOR_DIALOGUE_BOX: ColorRGB = (30, 25, 25)
COLOR_DIALOGUE_BORDER: ColorRGB = (230, 180, 90)
COLOR_DIALOGUE_SPEAKER: ColorRGB = (230, 180, 90)
COLOR_DIALOGUE_HINT: ColorRGB = (170, 170, 170)
COLOR_DIALOGUE_BUTTON: ColorRGB = (60, 48, 40)
COLOR_DIALOGUE_BUTTON_HOVER: ColorRGB = (95, 75, 55)

# Cores da mesa de truco 2v2 (scenes/truco_match.py)
COLOR_TRUCO_BG: ColorRGB = (32, 26, 22)
COLOR_TRUCO_WOOD: ColorRGB = (104, 64, 36)
COLOR_TRUCO_FELT: ColorRGB = (28, 96, 62)
COLOR_TRUCO_FELT_LINE: ColorRGB = (60, 130, 90)
COLOR_TRUCO_TEAM_A: ColorRGB = (110, 180, 255)
COLOR_TRUCO_TEAM_B: ColorRGB = (255, 130, 110)
COLOR_TRUCO_DRAW: ColorRGB = (200, 200, 200)
COLOR_TRUCO_EMPTY_SLOT: ColorRGB = (70, 60, 55)
COLOR_TRUCO_BANNER_BG: ColorRGBA = (20, 16, 14, 225)
