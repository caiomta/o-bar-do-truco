---
title: Itens Coletáveis
aliases:
  - data/items.py
  - EffectType
  - Coletáveis
tags:
  - data
  - itens
  - coletaveis
source_files:
  - data/items.py
branch: main
commit: 455756c
---

# 🎁 Itens Coletáveis (`data/items.py`)

> [!abstract] Resumo
> `data/items.py` define o modelo `Item`, o enum de efeitos `EffectType`, a constante `PRELIMINARY_TABLES = (1, 2, 3)` e o catálogo dos **3 coletáveis oficiais de uso único** obtidos ao vencer cada mesa preliminar.

Parte de [[00 - Índice (MOC)]] · Integra com [[Inventário e Hooks de Itens]], [[Estado Global da Campanha]] e [[Motor Paulista 2v2]].

---

## 🧪 Catálogo Oficial dos 3 Itens

| `id` | Nome | Mesa de Origem (`source_table`) | `EffectType` | Hook no Motor | Descrição / Efeito | Ícone (`assets/items/`) |
| --- | --- | --- | --- | --- | --- | --- |
| `xray_glasses` | **Óculos de Raio-X** | Mesa `1` | `REVEAL_CARD` (`'reveal_card'`) | `reveal_card` | Revela uma carta da mão de um adversário na rodada atual | `xray_glasses.png` |
| `house_cachaca` | **Cachaça da Casa** | Mesa `2` | `CANCEL_TRUCO` (`'cancel_truco'`) | `cancel_truco` | Anula um pedido de aumento de truco feito pelos adversários | `house_cachaca.png` |
| `marked_deck` | **Baralho Marcado** | Mesa `3` | `SWAP_VIRA` (`'swap_vira'`) | `swap_vira` | Troca a carta vira da rodada atual, mudando a manilha | `marked_deck.png` |

---

## 🧱 Modelo `Item` e Validações

```python
@dataclass
class Item:
    id: str
    name: str
    description: str
    source_table: int
    effect_type: EffectType
    consumed: bool = False
```

### Regras de Validação em `__post_init__`
- `id`, `name` e `description` devem ser strings não vazias (`strip()`).
- `source_table` deve ser inteiro pertencente a `PRELIMINARY_TABLES` (`(1, 2, 3)`), rejeitando `bool`.
- `consumed` deve ser `bool` (`TypeError` caso contrário).
- `effect_type` é normalizado via `EffectType(self.effect_type)` (levanta `ValueError` para valores desconhecidos).

### Propriedades e Funções Auxiliares
- `item.is_available`: retorna `not self.consumed`.
- `item.clone()`: devolve nova cópia independente do item (usado para que cada campanha/teste tenha suas próprias instâncias mutáveis sem poluir o catálogo `_PLACEHOLDER_ITEMS`).
- `get_table_item(source_table: int) -> Item`: retorna um clone do item vinculado à mesa `1`, `2` ou `3` (usado por `GameState.record_table_victory()`).
- `create_placeholder_items() -> list[Item]`: retorna clones dos 3 itens de uma vez para testes de UI e motor.

---

## 🔄 Ciclo de Vida de um Item na Campanha

```mermaid
flowchart LR
    WIN["Vitória na Mesa 1/2/3"] --> GS["GameState.record_table_victory()"]
    GS --> GET["get_table_item(table_number)"]
    GET --> ADD["Inventory.add_item(item)"]
    ADD --> HUD["Exibido na HUD do Mapa\n(scenes/bar_map.py)"]
    ADD --> USE["Inventory.use_item(id, engine, ctx)"]
    USE --> HOOK["PaulistaTrucoEngine.<hook>()"]
    HOOK -->|success=True| CONS["item.consumed = True"]
    HOOK -->|success=False| KEEP["Item permanece disponível"]
```

---

## 📎 Conexões
- Relacionados: [[Inventário e Hooks de Itens]] · [[Estado Global da Campanha]] · [[Motor Paulista 2v2]] · [[Mapa do Bar]] · [[Pixel Art, Cartas e Pipeline]]
