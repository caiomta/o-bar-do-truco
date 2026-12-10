---
title: Estado Global da Campanha
aliases:
  - GameState
  - Progresso da Campanha
tags:
  - core
  - estado
  - progressao
source_files:
  - core/game_state.py
branch: main
commit: 455756c
---

# 🧭 Estado Global da Campanha (`GameState`)

> [!abstract] Resumo
> `core/game_state.py` centraliza todo o progresso persistente durante uma sessão de campanha: mesas preliminares vencidas, moedas obtidas, inventário de coletáveis, status do desafio final e reinício completo para um novo jogo.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 📦 Estrutura da Dataclass `GameState`

| Campo / Propriedade | Tipo | Padrão / Cálculo | Descrição |
| --- | --- | --- | --- |
| `inventory` | `Inventory` | `Inventory()` | Inventário de itens coletáveis (até 3 slots) — ver [[Inventário e Hooks de Itens]] |
| `defeated_tables` | `set[int]` | `set()` | Conjunto de mesas preliminares já vencidas (`1`, `2`, `3`) |
| `boss_defeated` | `bool` | `False` | Indica se o desafio final contra **Sr. Ovudo Dumpty** foi vencido |
| `current_table` | `int \| None` | `None` | Número da mesa preliminar atualmente em andamento |
| `last_match_won` | `bool \| None` | `None` | Resultado da última partida registrada (`True`, `False` ou `None`) |
| `coins` *(property)* | `int` | `len(self.defeated_tables)` | Quantidade de moedas conquistadas (**1 moeda por mesa preliminar vencida**) |
| `is_boss_unlocked` *(property)* | `bool` | `all(t in defeated_tables for t in (1, 2, 3))` | `True` somente quando as 3 mesas preliminares foram vencidas |

---

## ⚙️ Métodos e Regras de Negócio

### `is_table_defeated(table_number: int) -> bool`
- Retorna `True` se `table_number` estiver em `defeated_tables`.
- Rejeita explicitamente booleanos (`isinstance(table_number, bool)` retorna `False`, evitando que `True == 1` produza falso positivo).

### `record_table_victory(table_number: int) -> Item | None`
1. Valida que `table_number` é inteiro em `PRELIMINARY_TABLES` (`(1, 2, 3)`) e não é `bool` (caso contrário levanta `ValueError`).
2. Marca `self.last_match_won = True`.
3. **Idempotência**: se a mesa já estiver em `defeated_tables`, retorna `None` sem duplicar recompensa.
4. Adiciona `table_number` a `defeated_tables`.
5. Obtém uma nova instância do item de recompensa via `get_table_item(table_number)` ([[Itens Coletáveis]]) e tenta inseri-lo em `self.inventory.add_item(reward)`.
6. Retorna o `Item` adicionado, ou `None` se o inventário estiver cheio/duplicado.

### `record_boss_victory() -> None`
- Define `last_match_won = True` e `boss_defeated = True`.

### `record_defeat() -> None`
- Define `last_match_won = False`.

### `reset() -> None`
- Limpa o inventário (`self.inventory.clear()`), esvazia `defeated_tables` e redefine `boss_defeated = False`, `current_table = None` e `last_match_won = None`.
- Invocado por `OptionsScene.start_campaign()` em [[Menu Principal e Telas Finais]] ao iniciar ou reiniciar a campanha.

---

## 🔗 Integrações com Outros Módulos

```mermaid
flowchart LR
    GS["GameState\n(core/game_state.py)"]
    INV["Inventory\n(core/inventory.py)"]
    ITEMS["get_table_item\n(data/items.py)"]
    SM["SceneManager\n(scenes/manager.py)"]
    MAP["BarMapScene\n(scenes/bar_map.py)"]
    MENU["OptionsScene\n(scenes/main_menu.py)"]
    MAIN["main.py\n(_sync_audio)"]

    GS --> INV
    GS --> ITEMS
    SM -->|compartilha instância| GS
    MAP -->|record_table_victory / coins / is_boss_unlocked| GS
    MENU -->|reset| GS
    MAIN -->|observa coins e inventory.count| GS
```

- **Em [[Loop Principal e Entrada]]**: `_sync_audio()` monitora `game_state.coins` (toca SFX `'coin'`), `game_state.inventory.count` (toca SFX `'collect'`) e `game_state.is_boss_unlocked` (ativa trilha `'final'` ao entrar em `TRUCO`).
- **Em [[Mapa do Bar]]**: `on_enter()` processa o retorno `{'won': True, 'table_id': ...}` para registrar vitórias, atualizar visuais de mesas vencidas/Boss liberado e alimentar a HUD superior.

---

## 📎 Conexões
- Relacionados: [[Inventário e Hooks de Itens]] · [[Itens Coletáveis]] · [[Mapa do Bar]] · [[Máquina de Estados de Cenas]] · [[Loop Principal e Entrada]]
