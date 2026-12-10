"""Pixel art de boteco desenhada em código: tiles, personagens, retratos e ícones.

Cada desenho é uma grade de caracteres; cada caractere é uma cor de `PALETTE`
(`.` é transparente). A grade é ampliada sem suavizar (vizinho mais próximo)
para manter o visual de pixel art.

Estas superfícies são o *fallback* do `AssetLoader`: se existir um `.png` com o
mesmo nome em `assets/`, ele tem prioridade. Para gerar os `.png` a partir
daqui (e depois editá-los num editor de imagem), rode `python -m tools.gerar_arte`.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import pygame

type ColorRGB = tuple[int, int, int]
type Grid = Sequence[str]

PALETTE: dict[str, ColorRGB] = {
    'k': (34, 24, 20),  # contorno
    'n': (22, 22, 26),  # preto
    'w': (240, 230, 205),  # creme
    'W': (255, 255, 255),  # branco
    'r': (190, 40, 40),  # vermelho
    'R': (120, 25, 30),  # vermelho escuro
    'g': (40, 120, 60),  # feltro verde
    'G': (25, 80, 40),  # feltro escuro
    'b': (130, 80, 40),  # madeira
    'B': (85, 50, 25),  # madeira escura
    'l': (175, 115, 60),  # madeira clara
    'y': (235, 185, 60),  # dourado
    'Y': (180, 130, 30),  # dourado escuro
    's': (230, 180, 140),  # pele
    'S': (195, 140, 105),  # pele sombra
    'h': (60, 40, 30),  # cabelo / bigode
    'c': (60, 100, 170),  # camisa azul
    'C': (40, 65, 120),  # azul escuro
    'e': (236, 216, 180),  # casca de ovo
    'E': (204, 180, 140),  # casca sombra
    'p': (150, 80, 170),  # roxo
    'a': (120, 120, 120),  # cinza
    'A': (70, 70, 75),  # cinza escuro
    't': (70, 150, 150),  # azulejo
    'T': (40, 100, 105),  # azulejo escuro
    'q': (170, 210, 230),  # vidro
    'o': (225, 140, 60),  # gato laranja
    'i': (236, 198, 208),  # rosa claro
    'I': (205, 165, 180),  # rosa sombra
    'u': (178, 122, 88),  # pele marrom
    'U': (148, 98, 70),  # pele marrom sombra
    'd': (110, 145, 190),  # jeans
    'D': (70, 100, 145),  # jeans escuro
    'f': (196, 180, 152),  # ladrilho claro
    'F': (178, 162, 136),  # ladrilho claro rejunte
    'm': (140, 72, 58),  # ladrilho vermelho
    'M': (120, 60, 48),  # ladrilho vermelho rejunte
}

TILE_SCALE = 4  # 16x16 -> 64x64
PORTRAIT_SCALE = 9  # 20x20 -> 180x180
ICON_SCALE = 4  # 16x16 -> 64x64


def grid_to_surface(grid: Grid, scale: int = 1) -> pygame.Surface:
    """Converte uma grade de caracteres em superfície com transparência.

    Args:
        grid: Linhas de mesmo tamanho; cada caractere é uma chave de `PALETTE` ou `.`.
        scale: Fator de ampliação de cada pixel.

    Returns:
        Superfície `largura*scale` x `altura*scale`.

    Raises:
        ValueError: Se as linhas tiverem tamanhos diferentes ou houver cor desconhecida.
    """
    width = len(grid[0])
    if any(len(row) != width for row in grid):
        raise ValueError('Todas as linhas da grade precisam ter o mesmo tamanho.')

    surface = pygame.Surface((width, len(grid)), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, char in enumerate(row):
            if char == '.':
                continue
            if char not in PALETTE:
                raise ValueError(f'Cor desconhecida na grade: {char!r}.')
            surface.set_at((x, y), PALETTE[char])
    if scale == 1:
        return surface
    return pygame.transform.scale(surface, (width * scale, len(grid) * scale))


# --- Tiles do mapa (16x16) --------------------------------------------------


def _floor_grid() -> list[str]:
    """Ladrilho hidráulico xadrez em tons suaves, para não competir com os personagens."""
    rows: list[str] = []
    for y in range(16):
        row = ''
        for x in range(16):
            light = (x < 8) == (y < 8)
            edge = x % 8 == 7 or y % 8 == 7
            row += ('F' if edge else 'f') if light else ('M' if edge else 'm')
        rows.append(row)
    return rows


def _wall_grid() -> list[str]:
    """Azulejo verde-água com rejunte claro e brilho no canto."""
    rows: list[str] = []
    for y in range(16):
        row = ''
        for x in range(16):
            if x % 8 == 0 or y % 8 == 0:
                row += 'w'
            elif x % 8 == 1 and y % 8 == 1:
                row += 'q'
            elif x % 8 == 7 or y % 8 == 7:
                row += 'T'
            else:
                row += 't'
        rows.append(row)
    return rows


def _counter_grid() -> list[str]:
    """Balcão de madeira visto de cima, com borda clara e frente escura."""
    rows = ['B' * 16, 'l' * 16, 'l' * 16]
    for y in range(3, 13):
        rows.append('B' + 'b' * 14 + 'B' if y not in (7, 11) else 'B' + 'bbBBBbbbbbBBBb' + 'B')
    rows += ['B' * 16, 'B' * 16, 'k' * 16]
    return rows


_VIP_CARPET: Grid = [
    'RRRRRRRRRRRRRRRR',
    'RyyyyyyyyyyyyyyR',
    'RyrrrrrrrrrrrryR',
    'RyrrrrrrrrrrrryR',
    'RyrrrrrRRrrrrryR',
    'RyrrrrRrrRrrrryR',
    'RyrrrRrrrrRrrryR',
    'RyrrRrrrrrrRrryR',
    'RyrrRrrrrrrRrryR',
    'RyrrrRrrrrRrrryR',
    'RyrrrrRrrRrrrryR',
    'RyrrrrrRRrrrrryR',
    'RyrrrrrrrrrrrryR',
    'RyrrrrrrrrrrrryR',
    'RyyyyyyyyyyyyyyR',
    'RRRRRRRRRRRRRRRR',
]

_TABLE: Grid = [
    '................',
    '..BBBBBBBBBBBB..',
    '.BbbbbbbbbbbbbB.',
    '.BbGGGGGGGGGGbB.',
    '.BbGggggggggGbB.',
    '.BbGgwwgggggGbB.',
    '.BbGgwwggrrgGbB.',
    '.BbGggggggrrGbB.',
    '.BbGggyyggggGbB.',
    '.BbGggyyggggGbB.',
    '.BbGggggggggGbB.',
    '.BbGGGGGGGGGGbB.',
    '.BbbbbbbbbbbbbB.',
    '..BBBBBBBBBBBB..',
    '...BB......BB...',
    '................',
]

# Cordão atravessado na passagem da sala VIP (16x32 = 2 tiles): poste em cima,
# poste embaixo e a corda vermelha fechando a entrada entre eles.
_VIP_ROPE: Grid = [
    '................',
    '.......yy.......',
    '.......YY.......',
    '.......YYrr.....',
    '.......YY.rr....',
    '.......YY..r....',
    '......BYYB.rr...',
    '......BBBB..r...',
    '............r...',
    '............rr..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '.............r..',
    '............rr..',
    '............r...',
    '.......yy...r...',
    '.......YY..rr...',
    '.......YY.rr....',
    '.......YYrr.....',
    '.......YY.......',
    '.......YY.......',
    '......BYYB......',
    '......BBBB......',
    '................',
    '................',
]

# --- Personagens no mapa (16x16) ---------------------------------------------

_GARTO: Grid = [
    '....nnnnnnnn....',
    '...nnAnnnnAnn...',
    '..nnnnnnnnnnnn..',
    '..nnnssssssnnn..',
    '..nnsnssssnsnn..',
    '..nnssssssssnn..',
    '...nnsskkssnn...',
    '.....ssSSss.....',
    '...ddddsSdddd...',
    '..ddDddddddDdd..',
    '..sdddddddddds..',
    '..sdddddddddds..',
    '....DDDDDDDD....',
    '....DDD..DDD....',
    '....DDD..DDD....',
    '....kkk..kkk....',
]

_NPC_BEBADO: Grid = [
    '................',
    '................',
    '.....ssssss.....',
    '....assssssa....',
    '....sAAssAAs....',
    '....sssrrsss....',
    '....ssssssss....',
    '.....sskkss.....',
    '...pppppppppp...',
    '..pppppppppppp.w',
    '..sppppppppppsyY',
    '..sppppppppppsyY',
    '....AAAAAAAA....',
    '....AAA..AAA....',
    '...AAA....AAA...',
    '...kkk....kkk...',
]

_OVUDO: Grid = [
    '......BBBB......',
    '.....BBBBBB.....',
    '.....eeeeee.....',
    '....eeeeeeeE....',
    '...ehheeehheE...',
    '...eenneenneE...',
    '..eeeeeeeeeeEE..',
    '..eekeeeeeekEE..',
    '..eeekkkkkkeEE..',
    '..eeeeeeeeeeEE..',
    '..WwWwWwWwWwWw..',
    '.bbRRRRRRRRRRbb.',
    '.bbRRyRRRRyRRbb.',
    '...RRRR..RRRR...',
    '....ww....ww....',
    '...bbb....bbb...',
]

SPRITES: dict[str, Callable[[], Grid]] = {
    'floor': _floor_grid,
    'wall': _wall_grid,
    'counter': _counter_grid,
    'table': lambda: _TABLE,
    'vip_carpet': lambda: _VIP_CARPET,
    'vip_rope': lambda: _VIP_ROPE,
    'garto': lambda: _GARTO,
    'npc_bebado': lambda: _NPC_BEBADO,
    'ovudo': lambda: _OVUDO,
}

# --- Retratos (20x20) -----------------------------------------------------------
# Cada retrato tem uma base e, por expressão, as linhas do rosto que mudam.

_GARTO_PORTRAIT: Grid = [
    '.....nnnnnnnnnn.....',
    '...nnnAnnnnnnAnnn...',
    '..nnAnnnnnnnnnnAnn..',
    '..nnnnssssssssnnnn..',
    '.nnnnssssssssssnnnn.',
    '.nnAssssssssssssAnn.',
    '.nnnsshhsssshhssnnn.',
    '.nnnssWhsssshWssnnn.',
    '.nnnsssssSSsssssnnn.',
    '..nnsssssSSsssssnn..',
    '..nnssssmmmmssssnn..',
    '..nnssssssssssssnn..',
    '...nnssssssssssnn...',
    '....nnSssssssSnn....',
    '.......SSSSSS.......',
    '....dddsSSSSsddd....',
    '..dddddDsSSsDddddd..',
    '.ddDDdddDssDdddDDdd.',
    '.ddDDddddDDddddDDdd.',
    '.ddddddddDDdddddddd.',
]

_OVUDO_PORTRAIT: Grid = [
    '.......BBBBBB.......',
    '.......ByyyyB.......',
    '.....BBBBBBBBBB.....',
    '......eeeeeeeE......',
    '.....eeeeeeeeeE.....',
    '....eeeeeeeeeeeE....',
    '...eehhheeeehhheE...',
    '...eeWheeeehWeeeE...',
    '...eeeeeeeeeeeeeE...',
    '...eeeeeeEEeeeeeE...',
    '...eeeeeeeeeekeeE...',
    '...eeekkkkkkkeeeE...',
    '..eeeeeeeeeeeeeeEE..',
    '.WwWwWwWwWwWwWwWwWw.',
    '.bBbWwWwWwWwWwWwbBb.',
    '.bBbRRRRRRRRRRRRbBb.',
    '.bbBRRyRRRRRRyRRBbb.',
    'bybbRRRRRRRRRRRRbbyb',
    'bBbbRRyRRRRRRyRRbbBb',
    'bbbbRRRRRRRRRRRRbbbb',
]

# Paródias: só traços gerais dos originais, sem copiar o visual exato.
_TSUNEIDE_PORTRAIT: Grid = [
    '....................',
    '......yyyyyyyy......',
    '....yyyyyyyyyyyy....',
    '...yyyyYyyyyyyyyy...',
    '...yyYssssssssYyy...',
    '...yYsssspsssssYy...',
    '...yYshhsssshhsYy...',
    '...yysWhsssshWsyy...',
    '...yyssssSSssssyy...',
    '..yyyssssSSssssyyy..',
    '..yyysssmmmmsssyyy..',
    '..yyyYssssssssYyyy..',
    '..yyyY.SSSSSS.Yyyy..',
    '..yyyYggaSSaggYyyy..',
    '.yyggggaaaaaaggggyy.',
    '.yGggggaaaaaaggggGy.',
    '.GgggggaaaaaagggggG.',
    'GggggggaaaaaaggggggG',
    'GggggggaaaaaaggggggG',
    'GGGGGGGGGGGGGGGGGGGG',
]

_SEU_MADRUGADA_PORTRAIT: Grid = [
    '....................',
    '.......wwwwww.......',
    '......wwwwwwwwE.....',
    '.....wwwwwwwwwwE....',
    '....EEEEEEEEEEEEEE..',
    '.....hhssssssshh....',
    '.....hhhssssshhh....',
    '......shhssshhs.....',
    '......sWnsssWns.....',
    '......Sssssssss.....',
    '......SsssSssSs.....',
    '......SssSSsssS.....',
    '......SshhhhhsS.....',
    '.......sssssss......',
    '.......sssmmss......',
    '........sssss.......',
    '.........SSS........',
    '.....dddnnnnnddd....',
    '...dddddnnnnndddd...',
    '..ddDdddnnnnndddDd..',
]

_TIRION_PORTRAIT: Grid = [
    '....................',
    '.....YyyyyyyyyY.....',
    '....YyyYyyyyYyyY....',
    '...YyyyyyyyyyyyyY...',
    '...YyyYssssssYyyY...',
    '...YyYssssssssYyY...',
    '...YysYYssssYYsyY...',
    '...YysWgssssnWsyY...',
    '...YysssmSSssssyY...',
    '...YysssssSmsssyY...',
    '...YYsssmmmmsssYY...',
    '...YYYYssssssYYYY...',
    '....YYYYYYYYYYYY....',
    '......YYYYYYYY......',
    '.......SSSSSS.......',
    '....RRRRyyyyRRRR....',
    '..RRRRRRRyyRRRRRRR..',
    '.RRrRRRRRyyRRRRRrRR.',
    '.RRrRRRRRyyRRRRRrRR.',
    '.RRRRRRRRyyRRRRRRRR.',
]

_CAIO_PORTRAIT: Grid = [
    '.....hhbhhhhbhh.....',
    '....hhhhhbhhhhhh....',
    '...hhbhhhhhhhhbhh...',
    '...hhhhhbhhbhhhhh...',
    '...hhhhhhhhhhhhhh...',
    '...hhssshhssssshh...',
    '....shhhsssshhhs....',
    '....ssWnssssWnss....',
    '....sssssSSsssss....',
    '....sssssSSsssss....',
    '....sskWWWWWWkss....',
    '....sssmmmmmmsss....',
    '.....ssssssssss.....',
    '......ssssssss......',
    '......nnSSSSnn......',
    '....nnnnASSAnnnn....',
    '..nnnnnGAaaAnnnnnn..',
    '.nnnnnrrnaannnnnnnn.',
    '.nnnnnnrnaannnnnnnn.',
    '.nnnnnnnnaannnnnnnn.',
]

_LUCAS_PORTRAIT: Grid = [
    '.....nnAnnnnAnn.....',
    '...nnnnnnAnnnnnnn...',
    '..nnAnnnnnnnnnnAnn..',
    '..nnnnnAnnnnAnnnnn..',
    '..nnnnnnnnnnnnnnnn..',
    '...nnuuuuuuuuuunn...',
    '....unnnuuuunnnu....',
    '....uUUUuuuuUUUu....',
    '....uuWnuuuuWnuu....',
    '....uuuuuUUuuuuu....',
    '...auuuuhhhhuuuua...',
    '....uuuummmmuuuu....',
    '.....uuuuhhuuuu.....',
    '......uuuhhuuu......',
    '.......UUUUUU.......',
    '...uuuWUUUUUUWuuu...',
    '..uuuuWWUUUUWWuuuu..',
    '.uuuuuWWWWWWWWuuuuu.',
    '.uuuuuWWWWWWWWuuuuu.',
    '.uuuuuWWWWWWWWuuuuu.',
]

_NATALIA_PORTRAIT: Grid = [
    '......hhhhhhhh......',
    '....hhhhhhhhhhhh....',
    '...hhhhhhhhhhhhhh...',
    '...hhhhsssssshhhh...',
    '..hhhsssssssssshhh..',
    '..hhhshhsssshhshhh..',
    '..hhhskksssskkshhh..',
    '..hhhkWnksskWnkhhh..',
    '..hhhskksssskkshhh..',
    '..hhhssssSSsssshhh..',
    '..hhhsssrrrrssshhh..',
    '..hhhhsssssssshhhh..',
    '..hhhhhsssssshhhhh..',
    '..hhhhhhSSSShhhhhh..',
    '.hhhhhnnSSSSnnhhhhh.',
    '.hhhhnnnnnnnnnnhhhh.',
    '.hhhnnnnnnnnnnnno.o.',
    'hhhhnnnrnnnnnnnnoooo',
    'hhhhnnryrnnnnnnnokok',
    'hhhhnnnrgnnnnnnnoooo',
]

_WILLIANA_PORTRAIT: Grid = [
    '.......WWrrWW.......',
    '.......WrrrrW.......',
    '......hWWrrWWh......',
    '....hhhhhhhhhhhh....',
    '...hhhhhsssssshhh...',
    '...hhhssssssssshh...',
    '...hhshhsssshhshhh..',
    '...hhsWnssssWnshhh..',
    '...hhssssSSsssshhh..',
    '...hhssssSSsssshhh..',
    '...hhsssmmmmssshhh..',
    '...hhhsssssssshhhh..',
    '...hhhhssssssshhhhh.',
    '..hhhhhhSSSShhhhhhh.',
    '.hhhhhWWSSSSWWhhhhhh',
    '.hhhWWWaWWWWaWWhhhhh',
    '.hhWWWWaWWWWaWWWhhhh',
    'hhWWWWWWaaaaWWWWWhhh',
    'hhWWWWWWWaaWWWWWWhhh',
    'hhWWWWWWWaaWWWWWWhhh',
]

_ZE_VINICIUS_PORTRAIT: Grid = [
    '....................',
    '......hhhhhhhh......',
    '.....hhhhhhhhhh.....',
    '....hhhhhhhhhhhh....',
    '....hsnnsssssssh....',
    '....ssssssssnnss....',
    '....aaaaassaaaaa....',
    '....asWnaaaaWnsa....',
    '....aaaaassaaaaa....',
    '....sssssSSsssss....',
    '...nnnnssSSssnnnn...',
    '...nnnnnnnnnnnnnn...',
    '...nnnnnmmmmnnnnn...',
    '...nnnnnnnnnnnnnn...',
    '....nnnnnnnnnnnn....',
    '.....nnnnnnnnnn.....',
    '..CCCCCnnnnnnCCCCC..',
    '.CCCCCCCCCCCCCCCCCC.',
    '.CCCcqcCCCCCCCCCCCC.',
    '.CCCCCCCCCCCCCCCCCC.',
]

_FERNANDA_PORTRAIT: Grid = [
    '......nnnnnnnn......',
    '....nnnnnnnnnnnn....',
    '...nnnnnnnnnnnnnn...',
    '...nnnnssssssnnnn...',
    '..nnnssssssssssnnn..',
    '..nnnsnnssssnnsnnn..',
    '..nnnsWhssssWhsnnn..',
    '..nnnssssSSssssnnn..',
    '..nnnssssSSssssnnn..',
    '..nnnsrWWWWWWrsnnn..',
    '..nnnssrrrrrrssnnn..',
    '..nnnnssssssssnnnn..',
    '.nnnnnnssssssnnnnnn.',
    '.nnhnnnnSSSSnnnnhnn.',
    '.nnnnhniSSSSinhnnnn.',
    'nnnhnniiiiiiiinnhnnn',
    'nnhnniiIiiiiIiinnhnn',
    'nhnnniicIiiIciinnnhn',
    'nnnhniiiIiiIiiinhnnn',
    'nnnnniicIiiIciinnnnn',
]

# Paródia de D'Arby, o Apostador (JoJo's Bizarre Adventure).
_DARBY_PORTRAIT: Grid = [
    '....................',
    '......hhhhhhhh......',
    '....hhhhhhhhhhhh....',
    '...gggggggggggggg...',
    '..gGGGGGGGGGGGGGGg..',
    '....hssssssssssh....',
    '....shhsssssshhs....',
    '....ssWnssssWnss....',
    '....sssssSSsssss....',
    '....sssssSSsssss....',
    '....sssssssssmss....',
    '....sssmmmmmmsss....',
    '.....ssssssssss.....',
    '......ssssssss......',
    '.......SSSSSS.......',
    '....RRRWWnnWWRRR....',
    '..RRRRRRWWWWRRRRRR..',
    '.RRRRRRRWWWWRRRWrWW.',
    '.RRRRRRRWWWWRRWWrWr.',
    '.RRRRRRRWWWWRRssss..',
]

# Paródia de Deadpool (Marvel): o mercenário tagarela.
_DEADPINGA_PORTRAIT: Grid = [
    '....................',
    '...a..........a.....',
    '....a..rrrrrr.a.....',
    '.....arrrrrrrra.....',
    '....rrrrrrrrrrrr....',
    '....rrrrrrrrrrrr....',
    '...rrnnnrrrrnnnrr...',
    '...rnnWWnrrnWWnnr...',
    '...rnnWWWnnWWWnnr...',
    '...rrnnnnrrnnnnrr...',
    '...rrrrrrrrrrrrrr...',
    '....rrrrrRRrrrrr....',
    '....rrrrrrrrrrrr....',
    '.....rrrRRRRrrr.....',
    '......rrrrrrrr......',
    '........RRRR........',
    '....nnrrrrrrrrnn....',
    '..nnRrrrrnnrrrrRnn..',
    '.nnnRrrrnnnnrrrRnnn.',
    '.nnnRrrrrnnrrrrRnnn.',
]

# Mesma paleta do sprite do mapa: careca grisalho, nariz vermelho e camisa roxa.
_NPC_BEBADO_PORTRAIT: Grid = [
    '....................',
    '.......ssssss.......',
    '.....ssssssssss.....',
    '....ssssssssssss....',
    '...aassssssssssaa...',
    '...aasAAssssAAsaa...',
    '...aasWnssssnWsaa...',
    '...aarsssrrsssraa...',
    '....sssssrrsssss....',
    '....SaaakkkkkaaS....',
    '.....SaaaaaaaaS.....',
    '.......SSSSSS.......',
    '....pppSSSSSSppp....',
    '..ppppppSSpppp.wWw..',
    '.pppppppppppppwwwww.',
    '.ppppppppppppskyyYk.',
    '.pppppppppppsskyyYkk',
    '.pppppyppppppskyyYkk',
    '.ppppppppppppskyyYk.',
    '.ppppppppppppskkkkk.',
]

PORTRAIT_EXPRESSIONS: dict[str, dict[str, dict[int, str]]] = {
    'garto': {
        'preocupado': {
            5: '.nnAsssssssssssqAnn.',
            6: '.nnnssshhsshhsssnnn.',
            10: '..nnsssssmmsssssnn..',
        },
        'determinado': {
            6: '.nnnshhhsssshhhsnnn.',
            10: '..nnssskmmmmksssnn..',
        },
    },
    'ovudo': {
        'serio': {
            6: '...ehhhheeeehhhhE...',
            10: '...eeeeeeeeeeeeeE...',
            11: '...eeeekkkkkkeeeE...',
        },
        'sorrindo': {
            10: '...eekeeeeeeeekeE...',
            11: '...eeekkkkkkkkeeE...',
        },
    },
}

PORTRAITS: dict[str, Grid] = {
    'garto': _GARTO_PORTRAIT,
    'ovudo': _OVUDO_PORTRAIT,
    'tsuneide': _TSUNEIDE_PORTRAIT,
    'seu_madrugada': _SEU_MADRUGADA_PORTRAIT,
    'tirion': _TIRION_PORTRAIT,
    'caio': _CAIO_PORTRAIT,
    'lucas': _LUCAS_PORTRAIT,
    'natalia': _NATALIA_PORTRAIT,
    'williana': _WILLIANA_PORTRAIT,
    'ze_vinicius': _ZE_VINICIUS_PORTRAIT,
    'fernanda': _FERNANDA_PORTRAIT,
    'darby': _DARBY_PORTRAIT,
    'deadpinga': _DEADPINGA_PORTRAIT,
    'npc_bebado': _NPC_BEBADO_PORTRAIT,
}

# --- Ícones (16x16) ---------------------------------------------------------------

_MARKED_DECK: Grid = [
    '................',
    '................',
    '.....kkkkkkkkk..',
    '....kkrrrrrrrk..',
    '...kkrrRrrRrrk..',
    '..kkrrrrrrrrrk..',
    '..krrRrrrrRrrk..',
    '..krrrRrrRrrrk..',
    '..krrrrRRrrrrk..',
    '..krrrrRRrrrrk..',
    '..krrrRrrRrrrk..',
    '..krrRrrrrRrrk..',
    '..krrrrrrrryyk..',
    '..kkkkkkkkkkkk..',
    '................',
    '................',
]

# --- Ícones detalhados (32x32) ----------------------------------------------------

DETAILED_ICON_SIZE = 32
DETAILED_ICON_SCALE = 2  # 32x32 -> 64x64

GAME_ACRONYM = 'OBT'  # O Bar do Truco

_TINY_FONT: dict[str, Grid] = {
    'O': ['xxx', 'x.x', 'x.x', 'x.x', 'xxx'],
    'B': ['xx.', 'x.x', 'xx.', 'x.x', 'xx.'],
    'T': ['xxx', '.x.', '.x.', '.x.', '.x.'],
    'C': ['xxx', 'x..', 'x..', 'x..', 'xxx'],
    'A': ['.x.', 'x.x', 'xxx', 'x.x', 'x.x'],
    'R': ['xx.', 'x.x', 'xx.', 'x.x', 'x.x'],
    'U': ['x.x', 'x.x', 'x.x', 'x.x', 'xxx'],
    'D': ['xx.', 'x.x', 'x.x', 'x.x', 'xx.'],
}

_SKULL: Grid = ['.xxx.', 'xxxxx', 'x.x.x', 'xxxxx', '.x.x.']


def _stamp(surface: pygame.Surface, glyph: Grid, x: int, y: int, color: ColorRGB) -> None:
    """Pinta os pixels `x` de `glyph` em `surface` a partir de `(x, y)`."""
    for dy, row in enumerate(glyph):
        for dx, char in enumerate(row):
            if char == 'x':
                surface.set_at((x + dx, y + dy), color)


def tiny_text_width(text: str) -> int:
    """Largura em pixels de `text` na fonte 3x5 (1 pixel entre letras).

    Args:
        text: Texto com letras de `_TINY_FONT`.

    Returns:
        Largura total em pixels.
    """
    return 4 * len(text) - 1 if text else 0


def _tiny_text(surface: pygame.Surface, text: str, x: int, y: int, color: ColorRGB) -> None:
    """Escreve `text` na fonte 3x5 a partir de `(x, y)`."""
    for index, letter in enumerate(text):
        _stamp(surface, _TINY_FONT[letter], x + 4 * index, y, color)


def _detailed_canvas() -> pygame.Surface:
    """Cria a tela transparente 32x32 dos ícones detalhados."""
    return pygame.Surface((DETAILED_ICON_SIZE, DETAILED_ICON_SIZE), pygame.SRCALPHA)


def _finish_detailed(surface: pygame.Surface) -> pygame.Surface:
    """Amplia o ícone 32x32 para 64x64 sem suavizar."""
    size = DETAILED_ICON_SIZE * DETAILED_ICON_SCALE
    return pygame.transform.scale(surface, (size, size))


_COIN_METALS: dict[str, tuple[ColorRGB, ColorRGB, ColorRGB]] = {
    # (face, brilho, sombra)
    'bronze': ((196, 120, 60), (236, 170, 110), (110, 60, 25)),
    'silver': ((190, 196, 206), (245, 247, 250), (105, 110, 125)),
    'gold': ((235, 185, 60), (255, 230, 130), (150, 100, 20)),
}


def _coin(metal: str) -> pygame.Surface:
    """Moeda de borda lisa com relevo, brilho e a sigla do jogo gravada."""
    face, light, dark = _COIN_METALS[metal]
    icon = _detailed_canvas()
    center = (16, 16)
    pygame.draw.circle(icon, dark, center, 14)
    pygame.draw.circle(icon, face, center, 13)
    pygame.draw.circle(icon, dark, center, 12, 1)
    pygame.draw.circle(icon, light, (center[0] - 1, center[1] - 1), 11, 1)

    width = tiny_text_width(GAME_ACRONYM)
    _tiny_text(icon, GAME_ACRONYM, center[0] - width // 2, center[1] - 2, dark)
    return _finish_detailed(icon)


type ColorRGBA = tuple[int, int, int, int]

_BOTTLE_OUTLINE: ColorRGB = (88, 92, 80)  # vidro transparente visto de lado
_CACHACA: ColorRGBA = (232, 204, 128, 200)  # dourado-palha translúcido
_CACHACA_SURFACE: ColorRGBA = (205, 170, 85, 230)  # linha onde o líquido termina
_GLASS_EMPTY: ColorRGBA = (214, 226, 222, 110)  # gargalo vazio
_GLASS_SHINE: ColorRGB = (250, 248, 236)
_CAPSULE: ColorRGB = (200, 168, 90)
_CAPSULE_DARK: ColorRGB = (130, 100, 45)
_LABEL_CREAM: ColorRGB = (242, 228, 194)
_LABEL_BAND: ColorRGB = (58, 34, 20)
_LABEL_GOLD: ColorRGB = (232, 182, 72)


def _centered_text(
    surface: pygame.Surface, text: str, y: int, color: ColorRGB, center_x: int
) -> None:
    """Escreve `text` na fonte 3x5, centralizado em `center_x`."""
    _tiny_text(surface, text, center_x - tiny_text_width(text) // 2, y, color)


def _house_cachaca() -> pygame.Surface:
    """Cachaça envelhecida da casa: garrafa alta âmbar, cápsula dourada e rótulo do bar.

    Desenhada direto em 64x64 (sem ampliar) para o nome ficar pequeno no rótulo.
    """
    icon = pygame.Surface((64, 64), pygame.SRCALPHA)
    center = 32

    body = pygame.Rect(18, 26, 28, 38)
    pygame.draw.rect(icon, _BOTTLE_OUTLINE, body, border_radius=6)
    pygame.draw.polygon(
        icon, _BOTTLE_OUTLINE, [(26, 12), (37, 12), (37, 19), (46, 28), (17, 28), (26, 19)]
    )
    inside = pygame.Surface(icon.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(inside, _CACHACA, body.inflate(-4, -4), border_radius=4)
    pygame.draw.polygon(
        inside, _GLASS_EMPTY, [(28, 13), (35, 13), (35, 20), (43, 29), (20, 29), (28, 20)]
    )
    pygame.draw.rect(inside, _CACHACA, pygame.Rect(20, 25, 24, 6))
    pygame.draw.polygon(
        inside, _GLASS_EMPTY, [(28, 13), (35, 13), (35, 20), (39, 24), (24, 24), (28, 20)]
    )
    pygame.draw.line(inside, _CACHACA_SURFACE, (23, 24), (40, 24))
    icon.blit(inside, (0, 0))

    pygame.draw.line(icon, _GLASS_SHINE, (30, 14), (30, 20))
    pygame.draw.line(icon, _GLASS_SHINE, (27, 22), (24, 25))
    pygame.draw.line(icon, _GLASS_SHINE, (22, 58), (22, 60))
    pygame.draw.line(icon, _GLASS_SHINE, (42, 28), (42, 31))

    pygame.draw.rect(icon, _CAPSULE_DARK, pygame.Rect(25, 0, 14, 14))
    pygame.draw.rect(icon, _CAPSULE, pygame.Rect(26, 0, 12, 13))
    for y in (4, 9):
        pygame.draw.line(icon, _CAPSULE_DARK, (26, y), (37, y))
    pygame.draw.line(icon, PALETTE['W'], (28, 1), (28, 3))

    label = pygame.Rect(20, 33, 24, 25)
    pygame.draw.rect(icon, _LABEL_CREAM, label)
    pygame.draw.rect(icon, _LABEL_GOLD, label, 1)
    pygame.draw.rect(icon, _LABEL_BAND, pygame.Rect(21, 34, 22, 8))
    _centered_text(icon, 'BAR', 35, _LABEL_GOLD, center)
    _centered_text(icon, 'DO', 43, _LABEL_BAND, center)
    _centered_text(icon, 'TRUCO', 49, _LABEL_BAND, center)
    pygame.draw.line(icon, _LABEL_GOLD, (25, 55), (38, 55))
    return icon


_METAL: ColorRGB = (90, 95, 110)
_METAL_DARK: ColorRGB = (30, 30, 38)
_LENS: ColorRGB = (8, 35, 30)
_SCANLINE: ColorRGB = (20, 85, 60)
_NEON: ColorRGB = (140, 255, 180)
_CYAN: ColorRGB = (0, 220, 255)


def _xray_glasses() -> pygame.Surface:
    """Óculos de raio-X tecnológicos: lentes verdes com varredura, ossos e caveira."""
    icon = _detailed_canvas()
    pygame.draw.rect(icon, _METAL_DARK, pygame.Rect(0, 13, 32, 4))
    pygame.draw.line(icon, _METAL, (0, 14), (31, 14))

    for x in (2, 17):
        housing = pygame.Rect(x, 7, 13, 17)
        pygame.draw.rect(icon, _METAL_DARK, housing, border_radius=4)
        pygame.draw.rect(icon, _METAL, housing.inflate(-2, -2), border_radius=3)
        lens = pygame.Rect(x + 2, 9, 9, 13)
        pygame.draw.rect(icon, _LENS, lens)
        for y in range(lens.top + 1, lens.bottom, 2):
            pygame.draw.line(icon, _SCANLINE, (lens.left, y), (lens.right - 1, y))
        pygame.draw.rect(icon, _CYAN, lens, 1)
        icon.set_at((lens.left + 1, lens.top + 1), PALETTE['W'])
        icon.set_at((lens.left + 2, lens.top + 1), PALETTE['W'])
    pygame.draw.rect(icon, _METAL, pygame.Rect(15, 13, 2, 3))

    pygame.draw.line(icon, _NEON, (6, 15), (10, 15))
    for x, y in ((5, 14), (5, 16), (11, 14), (11, 16)):
        icon.set_at((x, y), _NEON)
    _stamp(icon, _SKULL, 21, 13, _NEON)

    pygame.draw.line(icon, _METAL_DARK, (5, 7), (3, 2))
    icon.set_at((3, 1), PALETTE['r'])
    icon.set_at((2, 1), PALETTE['r'])
    icon.set_at((26, 8), PALETTE['r'])
    icon.set_at((24, 8), _NEON)
    return _finish_detailed(icon)


COIN_BY_TABLE: dict[int, str] = {
    1: 'coin_bronze',
    2: 'coin_silver',
    3: 'coin_gold',
}

ICONS: dict[str, Callable[[], pygame.Surface]] = {
    'coin_bronze': lambda: _coin('bronze'),
    'coin_silver': lambda: _coin('silver'),
    'coin_gold': lambda: _coin('gold'),
    'marked_deck': lambda: grid_to_surface(_MARKED_DECK, ICON_SCALE),
    'xray_glasses': _xray_glasses,
    'house_cachaca': _house_cachaca,
}


def sprite(name: str) -> pygame.Surface | None:
    """Desenha um tile ou personagem do mapa em 64x64.

    Args:
        name: Nome do sprite (chave de `SPRITES`).

    Returns:
        Superfície ampliada, ou `None` se o nome não existir.
    """
    factory = SPRITES.get(name)
    return grid_to_surface(factory(), TILE_SCALE) if factory is not None else None


def portrait(name: str, expression: str | None = None) -> pygame.Surface | None:
    """Desenha o retrato 180x180 de um personagem, com a expressão pedida.

    Args:
        name: Nome do retrato (ex.: `'garto'`).
        expression: Expressão (ex.: `'preocupado'`); desconhecida ou `None` usa a base.

    Returns:
        Superfície ampliada, ou `None` se o personagem não existir.
    """
    base = PORTRAITS.get(name)
    if base is None:
        return None
    rows = list(base)
    overrides = PORTRAIT_EXPRESSIONS.get(name, {}).get(expression or '', {})
    for index, row in overrides.items():
        rows[index] = row
    return grid_to_surface(rows, PORTRAIT_SCALE)


def icon(name: str) -> pygame.Surface | None:
    """Desenha o ícone 64x64 de uma moeda ou coletável.

    Args:
        name: Identificador do ícone (ex.: `'coin_gold'`, `'xray_glasses'`).

    Returns:
        Superfície ampliada, ou `None` se o ícone não existir.
    """
    factory = ICONS.get(name)
    return factory() if factory is not None else None
