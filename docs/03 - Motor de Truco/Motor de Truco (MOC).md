---
title: Motor de Truco (MOC)
aliases:
  - Pacote core/truco
  - Domínio de Truco
tags:
  - moc
  - truco
  - core/truco
source_files:
  - core/truco/__init__.py
branch: main
commit: 455756c
---

# 🃏 Motor de Truco Paulista 2v2 — MOC

> [!abstract] Resumo
> O pacote `core/truco/` implementa integralmente o domínio de **Truco Paulista 2v2** sem dependência de Pygame. Sua API pública é consolidada em `core/truco/__init__.py` (40 símbolos em `__all__`) e dividida entre cartas/baralho, regras puras, contratos de estado, gerenciamento de apostas, motor principal e inteligência artificial dos bots.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 🗂️ Módulos do Pacote `core/truco/`

| Arquivo | Nota de Documentação | Responsabilidade |
| --- | --- | --- |
| `cards.py` | [[Cartas, Baralho e Regras]] | `CardRank`, `CardSuit`, `Card` e protocolo `Deck` |
| `deck.py` | [[Cartas, Baralho e Regras]] | `PaulistaDeck` (baralho limpo de 40 cartas com RNG injetável) |
| `rules.py` | [[Cartas, Baralho e Regras]] | Manilha circular, força de cartas, resolução de vaza e melhor de 3 com empates |
| `states.py` | [[Estados e Apostas]] | Enums (`TeamId`, `SeatPosition`, `TrucoResponse`, `TrickOutcome`, `MatchPhase`) e dataclasses imutáveis (`MatchState`, `RoundState`, `PlayerState`, `BetState`, `TeamScores`, etc.) |
| `betting.py` | [[Estados e Apostas]] | `BetManager` — escada oficial `1 → 3 → 6 → 9 → 12` |
| `engine.py` | [[Motor Paulista 2v2]] | Protocolo `@runtime_checkable` `TrucoEngine` |
| `paulista_engine.py` | [[Motor Paulista 2v2]] | Implementação oficial `PaulistaTrucoEngine`, hooks de itens (`TrucoEffectHooks`), sinais e aplicação de decisões de bots |
| `bots.py` | [[IA dos Bots e Sinais]] | `BotRole`, `BotActionType`, `PartnerSignal`, `BotState`, `BotDecision` e protocolo `BotPolicy` |
| `bot_policy.py` | [[IA dos Bots e Sinais]] | `TrucoBotPolicy` — heurísticas de jogada, apostas, Mão de 11, blefe e falas contextuais |

---

## 🔄 Arquitetura Interna do Motor

```mermaid
graph TD
    UI["TrucoScene\n(scenes/truco_match.py)"] --> ENGINE["PaulistaTrucoEngine\n(paulista_engine.py)"]
    INV["Inventory\n(core/inventory.py)"] -.->|TrucoEffectHooks| ENGINE
    POLICY["TrucoBotPolicy\n(bot_policy.py)"] -->|lê MatchState| STATES["states.py"]
    POLICY -->|retorna BotDecision| ENGINE

    ENGINE --> DECK["PaulistaDeck\n(deck.py)"]
    ENGINE --> RULES["rules.py"]
    ENGINE --> BET["BetManager\n(betting.py)"]
    ENGINE --> STATES
    ENGINE --> BOTS["bots.py"]
    ENGINE --> TABLES["data/tables.py"]

    DECK --> CARDS["cards.py"]
    RULES --> CARDS
    RULES --> STATES
    BET --> STATES
    STATES --> CARDS
    STATES --> BOTS
```

---

## 🧭 Ciclo de Vida de uma Partida

```mermaid
stateDiagram-v2
    [*] --> WAITING_START : auto_start=False
    [*] --> PLAYING : auto_start=True (normal / Mão de Ferro)
    [*] --> AWAITING_HAND_OF_ELEVEN : 1 dupla com 11 pts
    WAITING_START --> PLAYING : start_hand()
    WAITING_START --> AWAITING_HAND_OF_ELEVEN : start_hand() com 11 pts

    AWAITING_HAND_OF_ELEVEN --> PLAYING : respond_hand_of_eleven(accept=True) [vale 3]
    AWAITING_HAND_OF_ELEVEN --> HAND_FINISHED : respond_hand_of_eleven(accept=False) [+1 rival]

    PLAYING --> AWAITING_TRUCO_RESPONSE : request_truco()
    AWAITING_TRUCO_RESPONSE --> PLAYING : ACCEPT ou cancel_truco()
    AWAITING_TRUCO_RESPONSE --> AWAITING_TRUCO_RESPONSE : RAISE (6 / 9 / 12)
    AWAITING_TRUCO_RESPONSE --> HAND_FINISHED : FOLD

    PLAYING --> PLAYING : play_card() / resolve_trick()
    PLAYING --> HAND_FINISHED : resolve_hand_winner() ou 3 empates

    HAND_FINISHED --> MATCH_FINISHED : award_points() >= 12
    HAND_FINISHED --> PLAYING : start_hand()
    HAND_FINISHED --> AWAITING_HAND_OF_ELEVEN : start_hand() [11 pts]
    MATCH_FINISHED --> [*]
```

---

## 📎 Conexões
- Detalhamento técnico: [[Cartas, Baralho e Regras]] · [[Estados e Apostas]] · [[Motor Paulista 2v2]] · [[IA dos Bots e Sinais]]
- Consumidores: [[Mesa de Truco (UI)]] · [[Catálogo de Mesas e Elenco]] · [[Inventário e Hooks de Itens]]
