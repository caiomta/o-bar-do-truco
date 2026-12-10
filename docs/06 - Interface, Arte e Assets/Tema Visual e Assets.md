---
title: Tema Visual e Assets
aliases:
  - ui/theme.py
  - AssetLoader
  - ui/assets_loader.py
tags:
  - ui
  - tema
  - assets
source_files:
  - ui/theme.py
  - ui/assets_loader.py
branch: main
commit: 455756c
---

# 🎨 Tema Visual e Carregamento de Assets

> [!abstract] Resumo
> `ui/theme.py` centraliza a paleta de cores de todas as telas do jogo, enquanto `ui/assets_loader.py` implementa `AssetLoader`: um carregador de imagens com cache e **fallback seguro em 3 camadas** que nunca levanta `FileNotFoundError`.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 🖌️ Paleta de Cores (`ui/theme.py`)

Define os aliases `ColorRGB = tuple[int, int, int]` e `ColorRGBA = tuple[int, int, int, int]` organizados em 4 blocos temáticos:

| Grupo | Constantes | Uso Principal |
| --- | --- | --- |
| **Mapa do Bar** | `COLOR_FLOOR`, `COLOR_WALL`, `COLOR_COUNTER`, `COLOR_TABLE`, `COLOR_TABLE_DEFEATED`, `COLOR_BOSS`, `COLOR_BOSS_LOCKED`, `COLOR_NPC`, `COLOR_PLAYER` | Fallback/status de cor em [[Mapa do Bar]] |
| **Interface e HUD** | `COLOR_TEXT`, `COLOR_TEXT_HIGHLIGHT` (dourado), `COLOR_TEXT_PROMPT`, `COLOR_TEXT_MUTED`, `COLOR_TEXT_HINT`, `COLOR_SHADOW`, `COLOR_ERROR`, `COLOR_SUCCESS`, `COLOR_HUD_BG`, `COLOR_HUD_BORDER`, `COLOR_HUD_BUTTON`, `COLOR_HUD_BUTTON_HOVER`, `COLOR_PLACEHOLDER_BG` | Menus, telas finais, barra HUD, feedback e [[Sistema de Áudio\|MuteIndicator]] |
| **Diálogos** | `COLOR_DIALOGUE_BG`, `COLOR_DIALOGUE_BOX`, `COLOR_DIALOGUE_BORDER`, `COLOR_DIALOGUE_SPEAKER`, `COLOR_DIALOGUE_HINT`, `COLOR_DIALOGUE_BUTTON`, `COLOR_DIALOGUE_BUTTON_HOVER` | Caixa, moldura e botões de [[Cena de Diálogos]] |
| **Mesa de Truco 2v2** | `COLOR_TRUCO_BG`, `COLOR_TRUCO_WOOD`, `COLOR_TRUCO_FELT`, `COLOR_TRUCO_FELT_LINE`, `COLOR_TRUCO_TEAM_A`, `COLOR_TRUCO_TEAM_B`, `COLOR_TRUCO_DRAW`, `COLOR_TRUCO_EMPTY_SLOT`, `COLOR_TRUCO_BANNER_BG` (RGBA alfa `225`) | Feltro, madeira, indicadores de vaza e banner de [[Mesa de Truco (UI)]] |

---

## 📦 Carregador de Imagens (`AssetLoader` em `ui/assets_loader.py`)

### Categorias Suportadas (`CATEGORIES`)
- `CARDS = 'cards'` — frente das 40 cartas (`<rank>_<suit>.png`) e verso (`back.png`).
- `SPRITES = 'sprites'` — tiles e personagens do mapa (`64 × 64` padrão).
- `PORTRAITS = 'portraits'` — retratos de personagens e variações de expressão (`180 × 180` padrão).
- `ITEMS = 'items'` — ícones de itens coletáveis e moedas (`64 × 64` padrão).

### Resolução em 3 Camadas (Fallback Seguro)

```mermaid
flowchart TD
    REQ["AssetLoader.image(category, name, size)"] --> CACHE{"Em self._cache?"}
    CACHE -- Sim --> RET["Retorna Surface em cache"]
    CACHE -- Não --> DISK{"assets/<cat>/<name>.png\nexiste e é válido?"}
    DISK -- Sim --> LOAD["pygame.image.load()\n+ convert_alpha() se display ativo"]
    DISK -- Não --> PROC{"Gerador procedural\n(_PROCEDURAL[cat]) retorna Surface?"}
    PROC -- Sim --> GEN["pixel_art / card_art\nem código"]
    PROC -- Não --> MISS["missing_surface()\nquadriculado magenta/preto"]
    LOAD --> SCALE["Scale se size != atual\n+ grava em _cache"]
    GEN --> SCALE
    MISS --> SCALE
    SCALE --> RET
```

### Métodos Especializados
- `has_image(category, name) -> bool`: verifica (com cache em `_available`) se existe arquivo em disco **ou** gerador procedural — retorna `False` quando cairia no quadriculado de emergência (usado por [[Cena de Diálogos]] e [[Mesa de Truco (UI)]] para decidir entre retrato real e avatar de iniciais).
- `sprite(name, size=None)`: atalho para `SPRITES`.
- `portrait(name, expression=None, size=None)`: tenta primeiro `<name>_<expression>` via `has_image`; se não existir, cai para `<name>`.
- `item_icon(item_id, size=None)`: atalho para `ITEMS`.
- `card(card, manilha=False, size=None)`: carrega `<rank>_<suit>` e, quando `manilha=True`, aplica `card_art.highlight_manilha(face)` (borda dourada + estrela) e cacheia sob a chave `f'{name}#manilha'`.
- `card_back(size=None)`: carrega `'back'` em `CARDS`.

---

## 📎 Conexões
- Relacionados: [[Pixel Art, Cartas e Pipeline]] · [[Mapa do Bar]] · [[Cena de Diálogos]] · [[Mesa de Truco (UI)]] · [[Sistema de Áudio]]
