---
title: Inventário e Hooks de Itens
aliases:
  - Inventory
  - TrucoEffectHooks
  - EffectResult
tags:
  - core
  - inventario
  - itens
  - contratos
source_files:
  - core/inventory.py
branch: main
commit: 455756c
---

# 🎒 Inventário e Hooks de Itens

> [!abstract] Resumo
> `core/inventory.py` gerencia o inventário de até **3 itens coletáveis** de uso único (`Inventory`) e define o protocolo de integração (`TrucoEffectHooks`) e o resultado estruturado (`EffectResult`) usados para acionar efeitos no [[Motor Paulista 2v2|PaulistaTrucoEngine]].

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 📐 Constantes e Tipos

| Símbolo | Definição | Função |
| --- | --- | --- |
| `MAX_CAPACITY` | `3` | Capacidade máxima padrão do inventário (1 item por mesa preliminar) |
| `EffectContext` | `type EffectContext = dict[str, object]` | Dicionário contextual repassado aos hooks do motor |
| `EFFECT_HOOKS` | `dict[EffectType, str]` | Mapa oficial entre `EffectType` e o nome do método no executor |

### Mapeamento `EFFECT_HOOKS`

| `EffectType` (em [[Itens Coletáveis]]) | Nome do Hook no Motor | Item Associado |
| --- | --- | --- |
| `EffectType.REVEAL_CARD` | `'reveal_card'` | Óculos de Raio-X (`xray_glasses`) |
| `EffectType.CANCEL_TRUCO` | `'cancel_truco'` | Cachaça da Casa (`house_cachaca`) |
| `EffectType.SWAP_VIRA` | `'swap_vira'` | Baralho Marcado (`marked_deck`) |

---

## 🧱 Estruturas e Contratos

### `EffectResult` (`@dataclass(frozen=True)`)
Retorno estruturado da execução de um hook de item:
- `success: bool` — indica se o efeito foi aplicado (o item **só é consumido se `success == True`**).
- `effect_type: EffectType | None = None` — tipo do efeito tentado.
- `message: str = ''` — mensagem legível para feedback na UI ou logs.
- `data: dict[str, object] = field(default_factory=dict)` — payload extra (ex.: carta revelada, valor restaurado da aposta, nova vira/manilha).

### `TrucoEffectHooks(Protocol)`
Contrato estrutural implementado por [[Motor Paulista 2v2|PaulistaTrucoEngine]]:
- `reveal_card(self, context: EffectContext) -> EffectResult`
- `cancel_truco(self, context: EffectContext) -> EffectResult`
- `swap_vira(self, context: EffectContext) -> EffectResult`

---

## 🧰 Classe `Inventory`

Mantém os itens em `self._items: dict[str, Item]` (preservando ordem de coleta e impedindo IDs duplicados).

### Propriedades
- `max_capacity: int` — capacidade configurada (validada como inteiro positivo, rejeitando `bool`).
- `count: int` — total de itens coletados (consumidos ou não).
- `available_count: int` — total de itens ainda com `item.is_available == True`.
- `is_full: bool` — `len(self._items) >= self._max_capacity`.

### Operações Principais
- `add_item(item: Item) -> bool`: valida `isinstance(item, Item)` (senão `TypeError`); retorna `False` se cheio ou se `item.id` já existir.
- `get_item(item_id: str) -> Item | None`: consulta direta por ID.
- `list_items() -> list[Item]` / `list_available_items() -> list[Item]`: retornam novas listas.
- `can_use(item_id: str) -> bool`: verdadeiro se o item existir e não estiver consumido.
- `summary() -> dict[str, int]`: retorna `{'collected': ..., 'available': ..., 'capacity': ...}`.
- `clear() -> None`: remove todos os itens (usado em `GameState.reset()`).

### Fluxo de Ativação (`use_item`)

```mermaid
flowchart TD
    START["inventory.use_item(item_id, executor, context)"] --> EXISTS{"Item existe no\ninventário?"}
    EXISTS -- Não --> FAIL1["EffectResult(success=False)\nItem não encontrado"]
    EXISTS -- Sim --> CONS{"item.consumed\n== True?"}
    CONS -- Sim --> FAIL2["EffectResult(success=False)\nItem já consumido"]
    CONS -- Não --> LOOKUP["hook_name = EFFECT_HOOKS[item.effect_type]\nhook = getattr(executor, hook_name, None)"]
    LOOKUP --> CALLABLE{"hook é callable?"}
    CALLABLE -- Não --> ERR1["raise NotImplementedError"]
    CALLABLE -- Sim --> EXEC["result = hook(dict(context))"]
    EXEC --> VALID{"isinstance(result,\nEffectResult)?"}
    VALID -- Não --> ERR2["raise TypeError"]
    VALID -- Sim --> OK{"result.success?"}
    OK -- Sim --> MARK["item.consumed = True"]
    MARK --> RET["Retorna result"]
    OK -- Não --> RET
```

> [!tip] Segurança contra desperdício de item
> Se o jogador tentar usar a **Cachaça da Casa** quando não há pedido de truco pendente dos adversários, ou o **Baralho Marcado** fora da fase `PLAYING`, o hook em [[Motor Paulista 2v2]] retorna `EffectResult(success=False, ...)` e `Inventory.use_item()` **preserva o item não consumido**.

---

## 📎 Conexões
- Relacionados: [[Itens Coletáveis]] · [[Estado Global da Campanha]] · [[Motor Paulista 2v2]] · [[Mapa do Bar]] · [[Pontos de Atenção e Roadmap]]
