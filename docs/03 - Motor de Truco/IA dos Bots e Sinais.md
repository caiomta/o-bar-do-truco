---
title: IA dos Bots e Sinais
aliases:
  - TrucoBotPolicy
  - PartnerSignal
  - BotState
  - BotPolicy
tags:
  - truco
  - ia
  - bots
  - sinais
  - core/truco
source_files:
  - core/truco/bots.py
  - core/truco/bot_policy.py
branch: main
commit: 455756c
---

# 🤖 IA dos Bots e Sistema de Sinais

> [!abstract] Resumo
> `core/truco/bots.py` define os contratos dos bots (`BotRole`, `BotActionType`, `PartnerSignal`, `BotState`, `BotDecision`, `BotPolicy`) e `core/truco/bot_policy.py` implementa a política heurística `TrucoBotPolicy` para o **bot parceiro cooperativo**, **adversários** e **Boss**.

Parte de [[Motor de Truco (MOC)]] · Índice: [[00 - Índice (MOC)]].

---

## 📋 Contratos de Bots (`core/truco/bots.py`)

### Papéis (`BotRole`) e Ações (`BotActionType`)
- `BotRole`: `PARTNER` (`'partner'`), `OPPONENT` (`'opponent'`), `BOSS` (`'boss'`).
- `BotActionType`: `PLAY_CARD`, `REQUEST_TRUCO`, `ACCEPT_TRUCO`, `FOLD_TRUCO`, `RAISE_TRUCO`.

### Sinais Táticos (`PartnerSignal`)

Os sinais enviados pelo jogador humano (Dupla A) ao parceiro são divididos em **duas categorias** para controle de consumo no [[Motor Paulista 2v2]]:

| Categoria | Sinal (`PartnerSignal`) | Intenção Tática | Resposta Imediata (`PARTNER_SIGNAL_ACK_SPEECHES`) | Consumido em |
| --- | --- | --- | --- | --- |
| `CARD_SIGNALS` | `WIN_FIRST` | Fazer a 1ª vaza (ou vaza de desempate) com carta forte | `"Beleza, vou fazer a primeira."` | `play_card()` |
| `CARD_SIGNALS` | `HOLD_WEAK` | Segurar / jogar carta fraca | `"Ok, vou segurar na tranquilidade."` | `play_card()` |
| `BET_SIGNALS` | `CAN_TRUCO` | Autoriza pedir Truco ou subir aposta (`RAISE`) | `"Vou meter bronca!"` | `request_truco()` / `respond_truco()` |
| `BET_SIGNALS` | `HAVE_MANILHA` | Informa que Gartô tem manilha (estimula Truco / Aceite / Raise) | `"Oxe, simbora então."` | `request_truco()` / `respond_truco()` |

### `BotState` e `BotDecision` (`frozen=True`)
- `BotState(player_id, role, bluff_tendency=0.0, is_bluffing=False, speech_pool=(), last_speech=None, pending_signal=None)` — valida `0.0 <= bluff_tendency <= 1.0`.
- `BotDecision(action, card_index=None, speech=None, is_bluff=False)` — valida `card_index >= 0` quando `action is PLAY_CARD`.

---

## 🧠 Política Heurística (`TrucoBotPolicy`)

`TrucoBotPolicy(rng=None)` implementa `BotPolicy` e avalia o `MatchState` com base nas forças de cartas (`get_card_strength`: `0..9` comuns, `101..104` manilhas; `>= 8` equivale a `2`, `3` ou manilha).

### Fluxo Principal (`decide`)

```mermaid
flowchart TD
    IN["decide(match_state, bot_state)"] --> P1{"phase ==\nAWAITING_HAND_OF_ELEVEN?"}
    P1 -- Sim --> H11["decide_hand_of_eleven()\n→ ACCEPT_TRUCO ou FOLD_TRUCO"]
    P1 -- Não --> P2{"phase ==\nAWAITING_TRUCO_RESPONSE?"}
    P2 -- Sim --> RESP["_decide_truco_response()\n→ RAISE / ACCEPT / FOLD"]
    P2 -- Não --> P3{"_should_request_truco()?"}
    P3 -- Sim --> REQ["REQUEST_TRUCO\n(is_bluff + fala contextual)"]
    P3 -- Não --> CARD["_choose_card_index()\n→ PLAY_CARD + fala contextual"]
```

### 1. Decisão na Mão de 11 (`decide_hand_of_eleven`)
- **Se `PARTNER`**:
  - Aceita automaticamente se `pending_signal in BET_SIGNALS`.
  - Avalia as **cartas somadas da dupla inteira** (conforme regra oficial em que parceiros mostram as mãos na Mão de 11): aceita se houver manilha (`>= 100`), ou `>= 2` cartas fortes (`>= 8`), ou média `>= 6.5` com máxima `>= 7`.
- **Se `OPPONENT` ou `BOSS`**:
  - Avalia a própria mão: aceita se tiver manilha, `>= 2` cartas fortes (`>= 8`) ou média `>= 6.5`.

### 2. Resposta a Pedido de Truco (`_decide_truco_response`)
1. **Sinais do parceiro (`PARTNER`)**:
   - `CAN_TRUCO`: responde `RAISE_TRUCO` se puder subir (`pending_value < 12` e pedido do rival), senão `ACCEPT_TRUCO`.
   - `HAVE_MANILHA`: responde `RAISE_TRUCO` se puder subir e tiver carta `>= 8`, senão `ACCEPT_TRUCO`.
2. **Mão muito forte**: se `can_raise` e `max_strength >= 102` (Espadilha, Copas ou Zap) → `RAISE_TRUCO`.
3. **Mão competitiva**: `max_strength >= 8` ou `avg_strength >= 6.5` → `ACCEPT_TRUCO`.
4. **Blefe**: com probabilidade `bluff_tendency * 0.5` → `ACCEPT_TRUCO` com `is_bluff=True`.
5. **Caso contrário**: `FOLD_TRUCO`.

### 3. Pedido Proativo de Truco (`_should_request_truco`)
Permitido apenas em `MatchPhase.PLAYING`, fora de Mão de 11/Ferro, se a própria dupla não foi a última `requester_team` e `current_value < 12`:
- Parceiro com `pending_signal in BET_SIGNALS` → `True` (não é blefe).
- Tem manilha (`max_strength >= 100`) ou `>= 2` cartas `>= 8` → `True`.
- Blefe probabilístico:
  - `BOSS`: `bluff_tendency * 0.45`
  - Demais papéis: `bluff_tendency * 0.30`
  - Quando dispara por blefe e `max(strengths) < 8`, marca `is_bluff = True`.

### 4. Escolha de Carta (`_choose_card_index`)
Ordem de prioridade tática:
1. Se só resta 1 carta, joga índice `0`.
2. **Dupla já lidera isoladamente a vaza atual** (`_is_team_winning_table`): economiza jogando a **mais fraca** (`weakest_idx`).
3. **Sinais para `PARTNER`**:
   - `HOLD_WEAK` → joga `weakest_idx`.
   - `WIN_FIRST` na 1ª vaza ou em desempate (`TrickOutcome.DRAW in trick_winners`) → joga `strongest_idx`.
4. **Mesa vazia (`table_lead is None`)**:
   - Se for a 2ª vaza e a dupla já venceu a 1ª → joga `weakest_idx` (cadencia a mão).
   - Caso contrário → abre com `strongest_idx`.
5. **Mesa com cartas**:
   - Se houver cartas capazes de **superar** a maior da mesa → joga a **menor carta vencedora** (otimização de recursos).
   - Se for `PARTNER` e a dupla já ganhou a 1ª vaza, tenta **empatar** (`tying_indices`) pois empate na 2ª/3ª dá vitória a quem fez a 1ª!
   - Senão, descarta `weakest_idx`.

### 5. Falas Contextuais do Parceiro
Além do `speech_pool` de [[Catálogo de Mesas e Elenco]], o parceiro emite falas situacionais curtas:
- Jogada leve quando a dupla já vence a vaza: `"Essa já é nossa, vou de leve!"`
- Cumprindo `HOLD_WEAK`: `"Jogando baixo, é contigo!"`
- Cumprindo `WIN_FIRST`: `"Vou garantir essa!"`
- Jogando manilha: `"Toma manilha na mesa!"`
- Apostando via sinal: `"É agora, TRUCO!"`, `"Com a tua manilha eu truco!"`, `"Pode subir que a gente banca!"`, `"Tamo dentro, aceito!"`
- Mão de 11: `"Mão boa, vamos jogar essa de 11!"` / `"Mão fraca, melhor correr dessa de 11."`

---

## 📎 Conexões
- Relacionados: [[Motor Paulista 2v2]] · [[Cartas, Baralho e Regras]] · [[Estados e Apostas]] · [[Catálogo de Mesas e Elenco]] · [[Mesa de Truco (UI)]]
