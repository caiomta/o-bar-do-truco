---
title: Mapa do Bar
aliases:
  - BarMapScene
  - Exploração do Bar
  - BAR_LAYOUT
tags:
  - scenes
  - mapa
  - exploracao
  - hud
source_files:
  - scenes/bar_map.py
branch: main
commit: 455756c
---

# 🍺 Mapa do Bar (`BarMapScene`)

> [!abstract] Resumo
> `scenes/bar_map.py` implementa a cena principal de exploração 2D (`SceneState.BAR_MAP`): salão em grid `20 × 11` tiles (`64 px`), protagonista Gartô Baleno com movimentação híbrida (teclado + mouse), colisão eixo a eixo, objetos interativos, progressão por 3 moedas e HUD superior com contador de coletáveis por tipo.

Parte de [[Máquina de Estados de Cenas]] · Índice: [[00 - Índice (MOC)]].

---

## 🗺️ Layout do Salão (`BAR_LAYOUT`)

Matriz `20 colunas × 11 linhas` com `TILE_SIZE = 64 px` (`1280 × 704 px`, ocupando quase toda a tela de `1280 × 720 px`; a faixa superior de `64 px` é ocupada pela HUD sobre a parede superior):

```text
WWWWWWWWWWWWWWWWWWWW
W..BBBBBBBB...W....W   B = Balcão | Área direita reservada ao Boss
W.............W....W
W..1.......2..W..O.W   1, 2, 3 = Mesas preliminares | O = Sr. Ovudo Dumpty (Boss)
W.............W....W
W........P.........W   P = Spawn de Gartô Baleno (Player)
W..................W   (passagem aberta para a sala VIP nas linhas 5-6)
W..3..........W....W
W.............W....W
W......N......W....W   N = NPC Bêbado
WWWWWWWWWWWWWWWWWWWW
```

### Mapeamento de Células, Sprites e Destinos

| Símbolo | Tipo | Sprite (`_CELL_SPRITES`) | `event_id` | Estado / Roteiro ao Interagir |
| --- | --- | --- | --- | --- |
| `.` | Piso (camada base `self.floor`) | `'floor'` | — | Caminhável |
| `W` | `Obstacle` | `'wall'` | — | Sólido |
| `B` | `Obstacle` | `'counter'` | — | Sólido |
| `1` | `Interactable` | `'table'` | `'mesa_1'` | `CUTSCENE('mesa_1')` → `TRUCO` |
| `2` | `Interactable` | `'table'` | `'mesa_2'` | `CUTSCENE('mesa_2')` → `TRUCO` |
| `3` | `Interactable` | `'table'` | `'mesa_3'` | `CUTSCENE('mesa_3')` → `TRUCO` |
| `O` | `Interactable` | `'ovudo'` | `'boss_ovudo'` | `< 3` moedas: `CUTSCENE('boss_bloqueado')`; `3` moedas: `CUTSCENE('desafio_final')` → `TRUCO` |
| `N` | `Interactable` | `'npc_bebado'` | `'npc_bebado'` | `CUTSCENE('npc_bebado')` |
| `P` | `Player` (`48 × 48` px) | `'garto'` | — | Protagonista |

---

## 🏃 Movimentação Híbrida e Colisão (`Player`)

A classe `Player(pygame.sprite.Sprite)` suporta dois modos que coexistem de forma fluida:
1. **Teclado (`WASD` ou Setas)**:
   - Normaliza vetor diagonal (`direction.normalize()`) para velocidade constante (`PLAYER_SPEED = 300 px/s`).
   - Qualquer tecla direcional cancela automaticamente um destino de clique (`clear_move_target()`).
2. **Clique do Mouse (Point-and-Click)**:
   - Clicar no chão define `player.set_move_target(mouse_pos)` e desenha um círculo indicador no destino.
   - Clicar em um `Interactable`:
     - Se já estiver próximo (`_is_near_interactable`, usando `player.rect.inflate(24, 24)`): dispara imediatamente `_trigger_interaction()`.
     - Se estiver longe: armazena em `self.pending_interactable` e caminha até o centro do objeto; ao entrar no raio de proximidade em `update()`, aciona automaticamente a interação.
   - Se o destino ficar bloqueado por obstáculo (`rect.x == prev_x and rect.y == prev_y` após colisão), o movimento por mouse é cancelado para evitar travamento.
3. **Resolução de Colisão**: executada separadamente no eixo X e depois no eixo Y contra o grupo `self.walls` (que contém tanto `Obstacle` quanto `Interactable`).

---

## 🖥️ HUD Superior e Feedbacks Visuais

### Barra Superior (`HUD_BAR_HEIGHT = 64 px`)
1. **Esquerda — Progresso de Moedas**: `Moedas: X/3` (e sufixo `(Boss Liberado!)` em dourado `COLOR_TEXT_HIGHLIGHT` quando `game_state.is_boss_unlocked`).
2. **Centro — Contador de Coletáveis por Tipo (`COLLECTIBLE_HUD_SPECS`)**:
   - `Óculos (Revelação): 0/1 | Cachaça (Blefe): 0/1 | Baralho (Vira): 0/1`
   - Atende diretamente ao requisito de exibir contador de itens coletados por tipo.
3. **Direita — Botão `[I] Inventário`** (`INVENTORY_BUTTON_RECT`): clicável ou ativável pela tecla `I`, transita para `SceneState.INVENTORY`.

### Indicadores no Mapa e Rodapé (`y = 688`)
- `_sync_interactable_visuals()` pinta mesas já vencidas com `COLOR_TABLE_DEFEATED` e o Boss trancado com `COLOR_BOSS_LOCKED`; quando voltam à cor base, restauram a arte (`sprite_image`).
- Rótulos acima de cada interativo incluem sufixo `[VENCIDA]` ou `[TRANCADO]`.
- Contorno de destaque (`inflate(6, 6)`) prioriza o objeto próximo (`nearby`) e, na ausência dele, o objeto sob o cursor (`hovered`).
- Mensagens temporárias (`FEEDBACK_DURATION = 2.5 s`) exibem avisos de vitória/recompensa (verde) ou erro/mesa já vencida (vermelho).

---

## 🔄 Fluxo de Interação e Retorno de Vitórias

```mermaid
flowchart TD
    TRIG["_trigger_interaction(obj)"] --> DEF{"Mesa já vencida?"}
    DEF -- Sim --> MSG["Feedback de erro (2.5s):\nMesa já foi vencida"]
    DEF -- Não --> BOSS{"boss_ovudo e\n!is_boss_unlocked?"}
    BOSS -- Sim --> LOCK["CUTSCENE: boss_bloqueado"]
    BOSS -- Não --> DLG{"Tem diálogo em\nTABLE_DIALOGUES?"}
    DLG -- Não (npc_bebado) --> NPC["CUTSCENE: npc_bebado"]
    DLG -- Sim --> PRE["CUTSCENE: mesa_X / desafio_final\ncom next_state=TRUCO + next_context"]
```

### Sincronização ao Voltar ao Mapa (`on_enter`)
Quando `BarMapScene.on_enter(context)` recebe `{'won': True, 'table_id': ...}` (ou `'event_id'`):
- Para `mesa_1`, `mesa_2` ou `mesa_3` ainda não derrotadas: chama `game_state.record_table_victory(table_number)`, concede o item correspondente ([[Itens Coletáveis]]) e exibe feedback com contagem de moedas e nome do item ganho.
- Para `boss_ovudo`: chama `game_state.record_boss_victory()` e exibe feedback de derrota do Boss.

---

## 📎 Conexões
- Relacionados: [[Estado Global da Campanha]] · [[Máquina de Estados de Cenas]] · [[Cena de Diálogos]] · [[Mesa de Truco (UI)]] · [[Tema Visual e Assets]] · [[Itens Coletáveis]]
