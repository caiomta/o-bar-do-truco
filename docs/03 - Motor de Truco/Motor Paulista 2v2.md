---
title: Motor Paulista 2v2
aliases:
  - PaulistaTrucoEngine
  - TrucoEngine
tags:
  - truco
  - motor
  - hooks
  - core/truco
source_files:
  - core/truco/engine.py
  - core/truco/paulista_engine.py
branch: main
commit: 455756c
---

# ⚙️ Motor de Truco Paulista 2v2 (`PaulistaTrucoEngine`)

> [!abstract] Resumo
> `core/truco/engine.py` define o protocolo `TrucoEngine`, e `core/truco/paulista_engine.py` fornece a implementação oficial `PaulistaTrucoEngine`, que também satisfaz o protocolo `TrucoEffectHooks` de [[Inventário e Hooks de Itens]] para executar os 3 itens coletáveis durante a partida.

Parte de [[Motor de Truco (MOC)]] · Índice: [[00 - Índice (MOC)]].

---

## 📜 Inicialização e Validação da Mesa

```python
PaulistaTrucoEngine(
    deck: Deck | None = None,
    players: tuple[PlayerState, ...] | None = None,
    initial_scores: TeamScores | None = None,
    auto_start: bool = True,
)
```

- Se `deck` for omitido, usa `PaulistaDeck()` ([[Cartas, Baralho e Regras]]).
- Se `players` for omitido, usa `build_table_players('mesa_1')` ([[Catálogo de Mesas e Elenco]]).
- `_validate_players()` garante rigorosamente:
  - Exatamente **4 jogadores**;
  - 4 `player_id` únicos;
  - Exatamente **2 jogadores em `TEAM_A`** e **2 em `TEAM_B`**.
- Se `initial_scores` já atingir `WINNING_SCORE (12)`, o motor nasce diretamente em `MatchPhase.MATCH_FINISHED`.
- Caso contrário, se `auto_start=True`, executa `start_hand()` automaticamente.

---

## 🔄 Fluxo de Métodos da Partida

| Método | Fase Exigida | O que faz |
| --- | --- | --- |
| `get_state()` | Qualquer | Retorna o snapshot imutável `MatchState` atual |
| `start_hand()` | Não `MATCH_FINISHED` | Reseta/embaralha baralho, distribui 3 cartas a cada jogador, sorteia vira/manilha, reseta `BetManager`, limpa `pending_signal`/`last_speech`/`is_bluffing` dos bots, define primeiro jogador após o carteador e detecta Mão de 11 / Mão de Ferro |
| `deal_cards()` | — | Delega `self._deck.deal(player_count=4, cards_per_player=3)` |
| `draw_vira()` | — | Retira a vira do baralho e devolve `(vira, get_manilha_rank(vira))` |
| `play_card(player_id, card_index)` | `PLAYING` | Valida turno e índice; move carta da mão para `table_cards`; avança turno no sentido da tupla `players`; consome `CARD_SIGNALS` do parceiro; se já houver 4 cartas na mesa, chama `resolve_trick()` automaticamente |
| `resolve_trick()` | 4 cartas na mesa | Usa `resolve_trick_winner()`; limpa `table_cards`; define próximo líder (vencedor da vaza ou quem abriu a vaza em caso de empate); verifica `resolve_hand_winner()` ou fim da 3ª vaza empatada chamando `_finish_hand()` |
| `request_truco(player_id)` | `PLAYING` (não Mão de 11/Ferro) | Chama `BetManager.request_raise()`; muda fase para `AWAITING_TRUCO_RESPONSE`; consome `BET_SIGNALS` do parceiro |
| `respond_truco(player_id, response)` | `AWAITING_TRUCO_RESPONSE` | Impede resposta da própria dupla solicitante; consome `BET_SIGNALS`; executa `ACCEPT` (volta a `PLAYING`), `FOLD` (`_finish_hand`) ou `RAISE` (mantém `AWAITING_TRUCO_RESPONSE` com novo degrau) |
| `respond_hand_of_eleven(player_id, accept)` | `AWAITING_HAND_OF_ELEVEN` | Somente a dupla com 11 pode decidir; `accept=True` fixa aposta em 3 e entra em `PLAYING`; `accept=False` encerra a mão dando 1 ponto à dupla rival |
| `award_points(team, points)` | Qualquer | Soma pontos via `TeamScores.with_points_added()` e promove fase para `MATCH_FINISHED` + `winner_team` ao alcançar `12` |
| `send_signal(player_id, signal)` | Qualquer (Team A) | Restrito a `TEAM_A`; registra `round_state.last_signal`, seta `pending_signal` e `last_speech` (via `PARTNER_SIGNAL_ACK_SPEECHES`) no bot com `BotRole.PARTNER` |
| `set_bot_feedback(player_id, speech, is_bluffing)` | Qualquer | Persiste `last_speech` e `is_bluffing` no `BotState` do bot |
| `apply_bot_decision(player_id, decision)` | Depende da ação | Despacha `BotDecision` para `respond_hand_of_eleven`, `play_card`, `request_truco` ou `respond_truco` e grava fala/blefe via `set_bot_feedback()` |

### Rotação do Carteador (`_finish_hand`)
Ao terminar uma mão, `_finish_hand()` gira `dealer_player_id` para o próximo assento da tupla `players`, coloca `phase = MatchPhase.HAND_FINISHED` e, se houver vencedor com `points > 0`, chama `award_points()`.

---

## ✨ Hooks de Itens Especiais (`TrucoEffectHooks` + `apply_item`)

O motor expõe os três hooks exigidos por [[Inventário e Hooks de Itens]] **e** a ponte unificada `apply_item(item_id, ItemEffectContext)` do protocolo `TrucoEngine`:

| Hook (`TrucoEffectHooks`) | Aliases aceitos em `apply_item` | Fases permitidas | Regra e Efeito no `MatchState` |
| --- | --- | --- | --- |
| `reveal_card(context)` | `'xray_glasses'`, `'reveal_card'` | `PLAYING`, `AWAITING_TRUCO_RESPONSE`, `AWAITING_HAND_OF_ELEVEN` | Revela uma carta ainda oculta de um jogador de `TEAM_B` (nunca da própria dupla), respeitando `target_player_id` e/ou `target_card_index` opcionais; adiciona `PlayedCard` em `round_state.revealed_cards` e retorna `data={'target_player_id', 'card'}` |
| `cancel_truco(context)` | `'house_cachaca'`, `'cancel_truco'` | `AWAITING_TRUCO_RESPONSE` | Só anula se `bet.requester_team is TeamId.TEAM_B` (impede anular pedido da própria dupla); restaura `bet.current_value` via `BetManager.set_current_value()`, volta para `PLAYING` e retorna `data={'current_value'}` |
| `swap_vira(context)` | `'marked_deck'`, `'swap_vira'` | Apenas `PLAYING` (bloqueia Mão de 11) | Retira nova vira do baralho (`draw_vira()`), atualiza `round_state.vira` e `round_state.manilha_rank`, e retorna `data={'vira', 'manilha_rank'}` |

```mermaid
flowchart LR
    INV["Inventory.use_item()"] -->|TrucoEffectHooks| H1["reveal_card()"]
    INV -->|TrucoEffectHooks| H2["cancel_truco()"]
    INV -->|TrucoEffectHooks| H3["swap_vira()"]
    PROTO["TrucoEngine.apply_item()"] --> H1
    PROTO --> H2
    PROTO --> H3
    H1 --> STATE["MatchState.round_state.revealed_cards"]
    H2 --> STATE2["MatchState.round_state.bet + phase=PLAYING"]
    H3 --> STATE3["MatchState.round_state.vira + manilha_rank"]
```

---

## 📎 Conexões
- Relacionados: [[Motor de Truco (MOC)]] · [[Estados e Apostas]] · [[IA dos Bots e Sinais]] · [[Inventário e Hooks de Itens]] · [[Itens Coletáveis]] · [[Mesa de Truco (UI)]]
