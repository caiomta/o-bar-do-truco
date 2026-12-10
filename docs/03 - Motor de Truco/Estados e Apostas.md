---
title: Estados e Apostas
aliases:
  - MatchState
  - BetManager
  - RoundState
  - Mão de 11
tags:
  - truco
  - estados
  - apostas
  - core/truco
source_files:
  - core/truco/states.py
  - core/truco/betting.py
branch: main
commit: 455756c
---

# 📊 Estados Imutáveis e Gerenciador de Apostas

> [!abstract] Resumo
> `core/truco/states.py` define todos os contratos imutáveis que representam o snapshot de uma partida de Truco 2v2 (`MatchState`), enquanto `core/truco/betting.py` implementa a máquina de apostas (`BetManager`) na escada oficial **1 → 3 → 6 → 9 → 12**.

Parte de [[Motor de Truco (MOC)]] · Índice: [[00 - Índice (MOC)]].

---

## 🔢 Constantes e Enums (`core/truco/states.py`)

- `BET_LADDER: tuple[int, ...] = (1, 3, 6, 9, 12)`
- `WINNING_SCORE: int = 12`

| Enum (`StrEnum`) | Valores | Significado |
| --- | --- | --- |
| `TeamId` | `'team_a'`, `'team_b'` | Dupla A (Gartô + Parceiro) vs. Dupla B (Rivais) |
| `SeatPosition` | `'bottom'`, `'right'`, `'top'`, `'left'` | Assentos anti-horários na mesa (ver [[Mesa de Truco (UI)]]) |
| `TrucoResponse` | `'accept'`, `'fold'`, `'raise'` | Aceitar, correr ou pedir aumento (6/9/12) |
| `TrickOutcome` | `'team_a'`, `'team_b'`, `'draw'` | Desfecho de cada vaza |
| `MatchPhase` | `'waiting_start'`, `'playing'`, `'awaiting_truco_response'`, `'awaiting_hand_of_eleven'`, `'hand_finished'`, `'match_finished'` | Fase do ciclo de vida da partida |

---

## 🧱 Dataclasses Imutáveis (`frozen=True`)

```mermaid
classDiagram
    class MatchState {
        +tuple~PlayerState~ players
        +TeamScores scores
        +str current_turn_player_id
        +str dealer_player_id
        +RoundState round_state
        +MatchPhase phase
        +TeamId? winner_team
        +human_player() PlayerState?
        +current_player() PlayerState
        +is_finished() bool
        +get_player(player_id) PlayerState
    }
    class TeamScores {
        +int team_a
        +int team_b
        +for_team(team) int
        +with_points_added(team, points) TeamScores
    }
    class PlayerState {
        +str player_id
        +str name
        +TeamId team
        +SeatPosition seat
        +tuple~Card~ hand
        +bool is_human
        +BotState? bot_state
    }
    class RoundState {
        +int hand_number
        +int trick_number
        +Card? vira
        +CardRank? manilha_rank
        +tuple~PlayedCard~ table_cards
        +tuple~TrickOutcome~ trick_winners
        +BetState bet
        +bool is_hand_of_eleven
        +bool is_iron_hand
        +PartnerSignal? last_signal
        +tuple~PlayedCard~ revealed_cards
    }
    class BetState {
        +int current_value
        +int? pending_value
        +TeamId? requester_team
        +bool awaiting_response
    }

    MatchState *-- TeamScores
    MatchState *-- PlayerState
    MatchState *-- RoundState
    RoundState *-- BetState
```

### Invariantes Validados em `__post_init__`
- `TeamScores`: impede pontuações negativas; `with_points_added()` aplica teto `min(WINNING_SCORE, ...)`.
- `PlayerState`: proíbe `is_human=True` com `bot_state` preenchido.
- `BetState`: exige `current_value` e `pending_value` dentro de `BET_LADDER`, e que `awaiting_response=True` tenha obrigatoriamente `pending_value` e `requester_team`.

### Tipos Auxiliares de Itens no Domínio de Truco
- `PlayedCard(player_id: str, card: Card)` — usado tanto em `round_state.table_cards` quanto em `round_state.revealed_cards` (revelações do item **Óculos de Raio-X**).
- `ItemEffectContext(player_id, target_player_id=None, target_card_index=None)` e `ItemEffectResult(applied, item_id, message)` — usados pelo método `TrucoEngine.apply_item(...)` (complementando `EffectResult` de [[Inventário e Hooks de Itens]]).

---

## 💰 Gerenciador de Apostas (`core/truco/betting.py`)

A classe `BetManager` encapsula a transição segura de `BetState` ao longo da escada `(1, 3, 6, 9, 12)`:

| Método | Comportamento | Validações / Exceções |
| --- | --- | --- |
| `reset()` | Volta para `BetState(current_value=1)` | — |
| `set_current_value(value)` | Fixa `current_value` sem pendência (usado na **Mão de 11** aceita em `3` e ao anular truco via **Cachaça da Casa**) | Validação de `BetState` (`value in BET_LADDER`) |
| `can_request_raise(team)` | Retorna `True` se `requester_team is not team` e ainda houver degrau acima na `BET_LADDER` | Bloqueia pedido consecutivo da mesma dupla e teto `12` |
| `request_raise(team)` | Se já houver pedido pendente do rival (contra-aumento / `RAISE`), promove `pending_value` para `current_value` e propõe o próximo degrau | `ValueError` se mesma dupla ou teto `12` |
| `accept()` | Promove `pending_value` para `current_value`, limpa `pending_value` e `awaiting_response = False` (mantendo `requester_team` para impedir a mesma dupla de pedir de novo na sequência!) | `ValueError` se não houver pedido pendente |
| `fold()` | Encerra o pedido e retorna `(requester_team, current_value)` — os pontos **antes** do aumento recusado | `ValueError` se não houver pedido pendente |

> [!tip] Detalhe crucial da regra paulista
> Ao executar `accept()`, `BetManager` **preserva `requester_team`**. Isso garante automaticamente que a dupla que pediu Truco (3) não possa pedir Seis (6) em seguida — apenas a dupla adversária poderá subir a aposta.

---

## ⚡ Regras Especiais de 11 Pontos

Controladas na abertura de mão em [[Motor Paulista 2v2|PaulistaTrucoEngine.start_hand()]]:
- **Mão de 11 (`is_hand_of_eleven = True`)**: apenas **uma** dupla está com `11` pontos.
  - A fase inicia em `MatchPhase.AWAITING_HAND_OF_ELEVEN`.
  - A dupla com 11 decide aceitar (passa para `PLAYING` valendo **3 pontos**) ou correr (encerra a mão cedendo **1 ponto** ao rival).
  - Pedidos de truco (`request_truco`) ficam proibidos.
  - Em [[Mesa de Truco (UI)]], quando a Dupla A está com 11 na fase `AWAITING_HAND_OF_ELEVEN`, as cartas do parceiro são exibidas abertas para o Gartô.
- **Mão de Ferro (`is_iron_hand = True`)**: **ambas** as duplas estão com `11 × 11`.
  - Inicia direto em `MatchPhase.PLAYING` valendo 1 ponto (o suficiente para fechar 12).
  - Pedidos de truco ficam proibidos.
  - Em [[Mesa de Truco (UI)]], as cartas do Gartô aparecem viradas para baixo ("no escuro").

---

## 📎 Conexões
- Anterior: [[Cartas, Baralho e Regras]]
- Próximos: [[Motor Paulista 2v2]] · [[IA dos Bots e Sinais]] · [[Mesa de Truco (UI)]]
