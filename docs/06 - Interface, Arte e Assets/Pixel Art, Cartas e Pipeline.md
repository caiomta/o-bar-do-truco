---
title: Pixel Art, Cartas e Pipeline
aliases:
  - ui/pixel_art.py
  - ui/card_art.py
  - tools/gerar_arte.py
  - Inventário de Assets
tags:
  - ui
  - arte
  - pixel-art
  - tools
  - assets
source_files:
  - ui/pixel_art.py
  - ui/card_art.py
  - tools/gerar_arte.py
branch: main
commit: 455756c
---

# 🖌️ Pixel Art Procedural, Cartas e Pipeline de Exportação

> [!abstract] Resumo
> Toda a arte 2D do jogo nasce de geradores procedurais em pixel art (`ui/pixel_art.py` e `ui/card_art.py`) usando escalonamento *nearest-neighbor* (`pygame.transform.scale`), e é exportada para `assets/**/*.png` pelo script CLI `tools/gerar_arte.py` — permitindo edição manual posterior nos `.png`, já que [[Tema Visual e Assets|AssetLoader]] sempre prioriza o disco.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 🧱 Pixel Art de Boteco (`ui/pixel_art.py`)

### Motor de Grades
- `PALETTE`: dicionário de **38 cores** mapeadas a caracteres únicos (`k` contorno, `w` creme, `r`/`R` vermelhos, `g`/`G` feltros, `b`/`B`/`l` madeiras, `y`/`Y` dourados, tons de pele, azulejo, jeans, ladrilho etc.; `.` = transparente).
- `grid_to_surface(grid, scale=1)`: converte uma matriz de strings em `pygame.Surface(..., SRCALPHA)` e amplia por fator inteiro sem suavização.
- Fonte bitmap própria `_TINY_FONT` (`3 × 5` px por letra, usada nas moedas `OBT` e no rótulo `BAR DO TRUCO` da garrafa de cachaça).

### Categorias Geradas

| Categoria | Resolução Base → Final | Itens Registrados |
| --- | --- | --- |
| **Sprites (`SPRITES`)** | `16 × 16` → `64 × 64` (`TILE_SCALE = 4`) | `floor`, `wall`, `counter`, `table`, `vip_carpet`, `vip_rope`, `garto`, `npc_bebado`, `ovudo` (9 sprites) |
| **Retratos (`PORTRAITS`)** | `20 × 20` → `180 × 180` (`PORTRAIT_SCALE = 9`) | `garto`, `ovudo`, `tsuneide`, `seu_madrugada`, `tirion`, `caio`, `lucas`, `natalia`, `williana`, `ze_vinicius`, `fernanda`, `darby`, `deadpinga` (13 bases) |
| **Expressões (`PORTRAIT_EXPRESSIONS`)** | Override linha-a-linha sobre a base `20 × 20` | `garto`: `preocupado`, `determinado`; `ovudo`: `serio`, `sorrindo` (+4 variações = **17 retratos**) |
| **Ícones (`ICONS`)** | `16 × 16` (`4×`), `32 × 32` (`2×`) ou `64 × 64` direto → `64 × 64` | `coin_bronze`, `coin_silver`, `coin_gold`, `marked_deck`, `xray_glasses`, `house_cachaca` (6 ícones) |

> [!note] Sprites prontos ainda não posicionados no mapa
> `vip_carpet` e `vip_rope` existem tanto em `ui/pixel_art.py` quanto exportados em `assets/sprites/`, mas ainda não são referenciados por `BAR_LAYOUT` em [[Mapa do Bar]]. Da mesma forma, `COIN_BY_TABLE = {1: 'coin_bronze', 2: 'coin_silver', 3: 'coin_gold'}` está pronto para uso em ícones de HUD/inventário.

---

## 🃏 Arte das Cartas (`ui/card_art.py`)

- Grade base: `CARD_GRID_SIZE = (24, 34)`, ampliada `4×` para `CARD_SIZE = (96, 136)`.
- **Naipes**: Ouros e Copas em vermelho (`PALETTE['r']`), Espadas e Paus em preto (`PALETTE['n']`).
- **Cartas numéricas e Ás (`4..7, A, 2, 3`)**: glifo do rank (`3 × 5`) + naipe pequeno (`5 × 5`) nos dois cantos opostos (o inferior espelhado 180°) e naipe grande (`9 × 9`) centralizado.
- **Figuras (`Q, J, K`)**: ilustração em meio corpo (`10 × 13`) espelhada de ponta-cabeça (carta de duas cabeças) dentro de moldura dourada (`frame = Rect(6, 3, 12, 28)`).
- **Verso (`render_card_back()`)**: fundo vinho (`R`) com grade diagonal vermelha (`r`), moldura creme e losango dourado central.
- **Destaque de Manilha (`highlight_manilha(surface)`)**: aplica borda dupla dourada (`y` e `Y`) e estrela `5 × 5` no canto superior direito — compatível com qualquer resolução e com `.png` editados à mão.

---

## 🛠️ Pipeline de Exportação (`tools/gerar_arte.py`)

Script CLI auxiliar de desenvolvimento (usa `SDL_VIDEODRIVER=dummy` para rodar sem janela gráfica):

```bash
# Gera apenas arquivos .png ausentes (preserva edições manuais)
python -m tools.gerar_arte

# Recria todos os arquivos .png a partir do código
python -m tools.gerar_arte --sobrescrever
```

### Inventário Completo de `assets/` na `main` (`455756c`)

| Subpasta | Qtd. Arquivos | Formato | Origem |
| --- | --- | --- | --- |
| `assets/cards/` | **41** (`40` cartas + `back.png`) | PNG (`96 × 136`) | `ui/card_art.py` via `tools/gerar_arte.py` |
| `assets/sprites/` | **9** | PNG (`64 × 64`) | `ui/pixel_art.py` via `tools/gerar_arte.py` |
| `assets/portraits/` | **17** (`13` bases + `4` expressões) | PNG (`180 × 180`) | `ui/pixel_art.py` via `tools/gerar_arte.py` |
| `assets/items/` | **6** (`3` moedas + `3` coletáveis) | PNG (`64 × 64`) | `ui/pixel_art.py` via `tools/gerar_arte.py` |
| `assets/audio/music/` | **3** (`menu`, `bar`, `final`) | WAV | Recursos de áudio ([[Sistema de Áudio]]) |
| `assets/audio/sfx/` | **7** (`card`, `truco`, `signal`, `coin`, `collect`, `victory`, `defeat`) | WAV | Recursos de áudio ([[Sistema de Áudio]]) |
| **Total** | **83 arquivos de mídia** | — | — |

---

## 📎 Conexões
- Relacionados: [[Tema Visual e Assets]] · [[Cartas, Baralho e Regras]] · [[Mesa de Truco (UI)]] · [[Cena de Diálogos]] · [[Mapa do Bar]] · [[Sistema de Áudio]]
