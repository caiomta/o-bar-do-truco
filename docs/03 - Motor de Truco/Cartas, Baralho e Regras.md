---
title: Cartas, Baralho e Regras
aliases:
  - PaulistaDeck
  - Regras do Truco Paulista
  - Manilha Circular
tags:
  - truco
  - regras
  - baralho
  - core/truco
source_files:
  - core/truco/cards.py
  - core/truco/deck.py
  - core/truco/rules.py
branch: main
commit: 455756c
---

# 🂡 Cartas, Baralho e Regras Puras

> [!abstract] Resumo
> Conjunto de módulos sem estado de partida que modelam o baralho limpo de 40 cartas do **Truco Paulista**, o cálculo da **manilha circular**, a hierarquia de forças de cartas/naipes e a resolução oficial de vazas e mãos (melhor de 3 com empates).

Parte de [[Motor de Truco (MOC)]] · Índice: [[00 - Índice (MOC)]].

---

## 🃏 Contratos de Cartas (`core/truco/cards.py`)

### `CardRank(StrEnum)` — Ordem Paulista Crescente
A ordem de declaração do enum **é a própria ordem oficial de força** (usada diretamente por `RANK_ORDER = tuple(CardRank)`):

| Índice (Força Comum) | Enum | Valor |
| --- | --- | --- |
| `0` | `FOUR` | `'4'` |
| `1` | `FIVE` | `'5'` |
| `2` | `SIX` | `'6'` |
| `3` | `SEVEN` | `'7'` |
| `4` | `QUEEN` | `'Q'` |
| `5` | `JACK` | `'J'` |
| `6` | `KING` | `'K'` |
| `7` | `ACE` | `'A'` |
| `8` | `TWO` | `'2'` |
| `9` | `THREE` | `'3'` |

> [!note] Baralho limpo
> Como no Truco Paulista oficial, **8, 9 e 10 não existem** no baralho (`10 valores × 4 naipes = 40 cartas`).

### `CardSuit(StrEnum)` — Naipes e Hierarquia de Manilhas

| Enum | Valor | Peso de Manilha (`SUIT_STRENGTH`) | Nome Popular |
| --- | --- | --- | --- |
| `DIAMONDS` | `'diamonds'` | `1` (força `101`) | Pica-fumo / Mole |
| `SPADES` | `'spades'` | `2` (força `102`) | Espadilha |
| `HEARTS` | `'hearts'` | `3` (força `103`) | Escopeta / Copas |
| `CLUBS` | `'clubs'` | `4` (força `104`) | **Zap** |

### `Card` e Protocolo `Deck`
- `Card(rank: CardRank, suit: CardSuit)` — dataclass imutável (`frozen=True`), hashable e usada como chave/valor em conjuntos (`revealed_cards`) e renderização em [[Pixel Art, Cartas e Pipeline|card_art.py]].
- `Deck(Protocol)` (`@runtime_checkable`) — define `reset()`, `shuffle()`, `draw_vira()` e `deal(player_count=4, cards_per_player=3)`.

---

## 🎲 Baralho Oficial (`core/truco/deck.py`)

A classe `PaulistaDeck` implementa o protocolo `Deck`:
- Aceita `rng: random.Random | None = None` no construtor para embaralhamento determinístico em testes.
- `remaining_count`: propriedade com o número de cartas restantes no monte.
- `reset()`: recria exatamente 40 cartas (`CardRank × CardSuit`) sem alterar o `rng`.
- `shuffle()`: embaralha in-place usando `self._rng.shuffle(self._cards)`.
- `draw_vira()`: retira do topo (`pop()`); levanta `ValueError` se o baralho estiver vazio.
- `deal(player_count=4, cards_per_player=3)`: valida inteiros positivos e saldo suficiente (`player_count * cards_per_player <= len(self._cards)`), retornando `tuple[tuple[Card, ...], ...]`.

> [!tip] Saldo de cartas durante a mão
> Em uma mão 2v2 são distribuídas `4 × 3 = 12` cartas + `1` vira = **13 cartas retiradas**, restando **27 cartas** no monte — garantindo margem de sobra para o efeito `swap_vira` do item **Baralho Marcado** ([[Itens Coletáveis]]).

---

## ⚖️ Regras Puras (`core/truco/rules.py`)

### Constantes
- `RANK_ORDER = tuple(CardRank)` (`4 < 5 < 6 < 7 < Q < J < K < A < 2 < 3`).
- `SUIT_STRENGTH = {DIAMONDS: 1, SPADES: 2, HEARTS: 3, CLUBS: 4}`.
- `MANILHA_BASE_STRENGTH = 100`.

### `get_manilha_rank(vira: Card) -> CardRank`
Calcula o próximo valor circular em `RANK_ORDER`:
`(RANK_ORDER.index(vira.rank) + 1) % len(RANK_ORDER)`.
- Exemplos: vira `7` → manilha `Q`; vira `3` → manilha `4`.

### `get_card_strength(card: Card, manilha_rank: CardRank) -> int`
- Se `card.rank is manilha_rank`: retorna `100 + SUIT_STRENGTH[card.suit]` (`101` a `104`).
- Caso contrário: retorna `RANK_ORDER.index(card.rank)` (`0` a `9`).
- Esse espaço numérico contínuo e inequívoco é consumido tanto pelo motor quanto pelas heurísticas de [[IA dos Bots e Sinais]] (onde cartas com força `>= 8`, isto é, `2`, `3` e manilhas, são consideradas fortes).

### `resolve_trick_winner(table_cards, manilha_rank, player_teams)`
- Avalia todas as `PlayedCard` da vaza contra `manilha_rank`.
- Identifica o conjunto `top_teams` das duplas que atingiram `max_strength`.
- Se `len(top_teams) > 1` (empate entre **duplas diferentes**): retorna `(TrickOutcome.DRAW, None)`.
- Caso contrário (inclusive se os dois parceiros empatarem na maior carta!): retorna `(TrickOutcome.TEAM_A | TEAM_B, winning_player_id)` com o primeiro jogador da dupla vencedora que atingiu a força máxima.

### `resolve_hand_winner(trick_winners: tuple[TrickOutcome, ...]) -> TeamId | None`
Aplica a tabela oficial de melhor de 3 vazas e empates (*cangou*) do Truco Paulista:

| Vaza 1 | Vaza 2 | Vaza 3 | Vencedor da Mão |
| --- | --- | --- | --- |
| A | A | — | `TEAM_A` |
| B | B | — | `TEAM_B` |
| Empate | A ou B | — | Quem venceu a **2ª vaza** |
| A ou B | Empate | — | Quem venceu a **1ª vaza** |
| Empate | Empate | A ou B | Quem venceu a **3ª vaza** |
| A | B | Empate | Quem venceu a **1ª vaza** (`TEAM_A`) |
| B | A | Empate | Quem venceu a **1ª vaza** (`TEAM_B`) |
| A | B | A ou B | Quem venceu a **3ª vaza** |
| Empate | Empate | Empate | `None` (ninguém pontua) |

---

## 📎 Conexões
- Próximos: [[Estados e Apostas]] · [[Motor Paulista 2v2]] · [[IA dos Bots e Sinais]]
- Arte das cartas: [[Pixel Art, Cartas e Pipeline]]
