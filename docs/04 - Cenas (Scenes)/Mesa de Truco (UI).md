---
title: Mesa de Truco (UI)
aliases:
  - TrucoScene
  - Layout da Mesa 2v2
  - detect_trick_result
tags:
  - scenes
  - truco
  - ui
source_files:
  - scenes/truco_match.py
branch: main
commit: 455756c
---

# 🃏 Mesa de Truco 2v2 (`TrucoScene`)

> [!abstract] Resumo
> `scenes/truco_match.py` implementa o layout completo de renderização da mesa de Truco Paulista 2v2 (`SceneState.TRUCO`) em `1280 × 720`, refletindo em tempo real o `MatchState` do [[Motor Paulista 2v2|PaulistaTrucoEngine]].

Parte de [[Máquina de Estados de Cenas]] · Índice: [[00 - Índice (MOC)]].

> [!warning] Escopo atual na branch `main` (`455756c`)
> Conforme a própria docstring de `scenes/truco_match.py`, na `main` esta cena **apenas renderiza o estado da partida** e permite retornar ao mapa com `Esc`. A interação de cliques nas cartas, loop de turnos dos bots, botões de aposta (issue `#20`) e interface de sinais para o parceiro (issue `#21`) foram desenhados para estender `TrucoScene.engine` e `TrucoScene.showing_trick_result`. Veja [[Pontos de Atenção e Roadmap]].

---

## 📐 Anatomia Visual em `1280 × 720`

| Região | Coordenadas / Dimensões | Conteúdo Renderizado |
| --- | --- | --- |
| **HUD Superior** | `0, 0, 1280 × 56` | Título da mesa (esquerda), placar `Dupla A X x Y Dupla B` (centro), 3 círculos de histórico das vazas (`A` azul / `B` coral / `E` cinza / vazio), valor da aposta (`Vale N` ou `Pedido: N` em destaque dourado) |
| **Mesa** | `TABLE_RECT = (230, 96, 820, 440)` | Moldura de madeira (`COLOR_TRUCO_WOOD`, `border_radius=140`), feltro verde (`COLOR_TRUCO_FELT`) e linha interna (`COLOR_TRUCO_FELT_LINE`) |
| **Vira e Manilha** | `VIRA_CENTER = (330, 365)` | Carta vira (`72 × 102`), rótulo `VIRA` acima e `Manilha: <rank>` dourado abaixo |
| **Assento `BOTTOM` (Gartô)** | Mão `(640, 622)`, Retrato `(450, 600)` | Cartas `96 × 136` (maiores) |
| **Assento `TOP` (Parceiro)** | Mão `(640, 140)`, Retrato `(470, 128)` | Cartas `64 × 90` |
| **Assento `LEFT` (Rival 2)** | Mão `(120, 420)`, Retrato `(120, 280)` | Cartas `64 × 90` |
| **Assento `RIGHT` (Rival 1)** | Mão `(1160, 420)`, Retrato `(1160, 280)` | Cartas `64 × 90` |
| **Cartas na Vaza** | `BOTTOM (640, 462)`, `TOP (640, 268)`, `LEFT (470, 365)`, `RIGHT (810, 365)` | Cartas `72 × 102` com destaque dourado se forem manilha |
| **Banner Central** | `BANNER_RECT` centralizado em `(640, 365)` | Aviso semitransparente de fim de vaza/mão por `TRICK_RESULT_SECONDS = 1.0 s` |
| **Barra de Status Inferior** | Centralizada em `(640, 706)` | Fase atual (`Vez de ...`, `Mão de 11`, `Aguardando resposta...`, `Fim da mão`, `Fim de jogo`, prefixado com `Mão de Ferro (11 x 11): cartas no escuro` quando ativo) |

---

## 👁️ Regras de Visibilidade das Cartas (`_is_face_up`)

`TrucoScene._is_face_up(state, player, card)` aplica exatamente as regras de informação oculta do Truco Paulista e dos itens especiais:

1. **Jogador Humano (`player.is_human`)**: cartas **abertas**, **exceto** durante **Mão de Ferro** (`is_iron_hand == True`), quando ficam viradas para baixo.
2. **Parceiro na Mão de 11**: se `phase is AWAITING_HAND_OF_ELEVEN` e `scores.team_a == 11` e `player.team is TEAM_A` → cartas do parceiro ficam **abertas** para o Gartô decidir.
3. **Cartas Reveladas por Item (Óculos de Raio-X)**: qualquer carta presente em `state.round_state.revealed_cards` aparece **aberta** na mão do rival (e o espaçamento da mão daquele bot se expande de `size[0] // 2` para `size[0] + 8` para tornar a carta legível).
4. **Demais casos**: exibe `assets.card_back(size=size)`.

---

## 🔍 Reconstrução de Fim de Vaza (`detect_trick_result`)

Como [[Motor Paulista 2v2|PaulistaTrucoEngine.play_card()]] chama `resolve_trick()` imediatamente na 4ª carta e limpa `round_state.table_cards`, a UI precisa reconstruir visualmente a 4ª carta para que o jogador consiga ver o desfecho antes de limpar a mesa:

1. Em `update(dt)`, `TrucoScene` compara `state is not self._last_state` (aproveitando que `MatchState` é imutável!).
2. `detect_trick_result(previous, current)` identifica:
   - Se a vaza terminou na mesma mão (`len(after.trick_winners) > len(before.trick_winners)`): concatena `before.table_cards` com as cartas que saíram das mãos dos jogadores (excluindo cartas já pertencentes à vaza seguinte) e monta a mensagem (`'Dupla A levou a vaza'`, `'Dupla B levou a vaza'` ou `'Empate na vaza'`).
   - Se também ocorreu fim de mão/partida (`_hand_result_message`): combina ambos com o separador `' · '` (renderizado em 2 linhas no banner central).
   - Se houve fim de mão sem nova vaza (ex.: `FOLD` no truco ou recusa na Mão de 11): retorna `TrickResult(cards=(), message=hand_message)`.
3. Enquanto `self.trick_result is not None` (`showing_trick_result == True`), as 4 cartas encerradas continuam visíveis na mesa por `1.0 s` junto ao banner central.

---

## 🖼️ Retratos e Cache por Mesa

- `PORTRAIT_BY_PLAYER = {'ovudo_dumpty': 'ovudo'}` mapeia IDs cujo nome de arquivo difere do `player_id`.
- Em `on_enter()`, `self._portraits.clear()` é chamado obrigatoriamente porque mesas diferentes reutilizam os IDs `'rival_1'` e `'rival_2'`.
- Quando não existe imagem para o `player_id` (caso de `'partner'`, `'rival_1'`, `'rival_2'`, `'capanga_ovudo'` na configuração atual de `data/tables.py`), gera avatar com `speaker_color` e `speaker_initials` importados de [[Cena de Diálogos]].

---

## 📎 Conexões
- Relacionados: [[Motor Paulista 2v2]] · [[Estados e Apostas]] · [[Catálogo de Mesas e Elenco]] · [[Tema Visual e Assets]] · [[Pixel Art, Cartas e Pipeline]] · [[Pontos de Atenção e Roadmap]]
