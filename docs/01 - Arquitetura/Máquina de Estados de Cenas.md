---
title: Máquina de Estados de Cenas
aliases:
  - SceneManager
  - SceneState
  - FSM de Cenas
tags:
  - arquitetura
  - scenes/manager
  - fsm
source_files:
  - scenes/manager.py
branch: main
commit: 455756c
---

# 🔀 Máquina de Estados de Cenas

> [!abstract] Resumo
> `scenes/manager.py` define a interface abstrata `Scene`, o enum `SceneState` e a máquina de estados finitos `SceneManager`, responsável por gerenciar o ciclo de vida, cache de instâncias, estado global compartilhado (`GameState`) e transições com contexto entre todas as telas do jogo.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## 📋 Estados Oficiais (`SceneState`)

```python
class SceneState(Enum):
    MAIN_MENU = 'main_menu'
    BAR_MAP   = 'bar_map'
    CUTSCENE  = 'cutscene'
    TRUCO     = 'truco'
    INVENTORY = 'inventory'
    VICTORY   = 'victory'
    DEFEAT    = 'defeat'
```

Os valores em string de `SceneState` são os mesmos aceitos pelo campo `"proxima_cena"` nos arquivos JSON de [[Sistema de Diálogos e Roteiros]] e convertidos por `_to_scene_state()` em [[Cena de Diálogos]].

---

## 🧱 Contrato `Scene(ABC)`

Toda cena herda de `Scene`, recebe `manager: SceneManager` no construtor e expõe a propriedade conveniente `self.game_state` (atalho para `self.manager.game_state`).

| Método Abstrato | Assinatura | Papel no Ciclo de Vida |
| --- | --- | --- |
| `on_enter` | `(context: SceneContext \| None = None) -> None` | Inicializa ou reinicia a cena ao ficar ativa com o dicionário de contexto |
| `on_exit` | `() -> None` | Limpeza leve ao sair da cena antes da entrada da próxima |
| `handle_events` | `(events: list[pygame.event.Event]) -> None` | Processa teclado e mouse do frame |
| `update` | `(dt: float) -> None` | Atualiza lógica, temporizadores e física com `dt` em segundos |
| `draw` | `(surface: pygame.Surface) -> None` | Renderiza a cena na superfície principal |

---

## ⚙️ Funcionamento do `SceneManager`

### Atributos e Propriedades
- `current_state: SceneState | None` — estado atualmente ativo.
- `current_scene: Scene | None` — instância da cena ativa.
- `previous_state: SceneState | None` — último estado **distinto** visitado antes do atual.
- `game_state: GameState` — instância única de [[Estado Global da Campanha]] compartilhada entre todas as cenas.
- `audio: AudioManager | None` — referência ao [[Sistema de Áudio|AudioManager]], atribuída em [[Loop Principal e Entrada]].

### Cache de Instâncias e Registro
- `register(state, factory)` registra uma `SceneFactory` (`Callable[[SceneManager], Scene]`) e descarta qualquer instância anterior em cache para aquele estado.
- Na primeira entrada em um estado via `change_scene(state, context)`, a fábrica é invocada e o objeto resultante é mantido em `self._instances[state]`.
- Por isso, cenas como [[Mapa do Bar]] preservam a posição do jogador entre idas e vindas, enquanto cenas reutilizáveis como [[Cena de Diálogos]] e [[Mesa de Truco (UI)]] reinicializam seu estado interno em `on_enter()`.

> [!note] Cópia defensiva de contexto
> Em `change_scene`, o `context` recebido é convertido via `dict(context) if context is not None else {}` antes de ser entregue a `next_scene.on_enter(payload)`, evitando mutações acidentais no dicionário original do chamador.

### Sequência de `change_scene(state, context)`
1. Valida se `state` está registrado em `_factories` (senão levanta `ValueError`).
2. Se houver cena ativa, chama `self._current_scene.on_exit()`.
3. Se `self._current_state` for diferente de `state`, atualiza `self._previous_state = self._current_state`.
4. Instancia a cena sob demanda caso ainda não exista em `_instances`.
5. Atualiza `_current_state` e `_current_scene`.
6. Chama `next_scene.on_enter(payload)`.

### Retorno com `go_back(context)`
- Transita de volta para `self._previous_state` (ou levanta `ValueError` se não houver estado anterior).
- **Cuidado importante já tratado no código**: como `DialogueScene` exige `dialogue_id` em `on_enter()`, cenas que podem ser abertas a partir de `CUTSCENE` (como `TrucoScene` e `PlaceholderScene`) verificam se `manager.previous_state is SceneState.CUTSCENE` e, nesse caso, voltam explicitamente para `SceneState.BAR_MAP` em vez de chamar `go_back()`.

---

## 🔄 Diagrama de Estados (FSM)

```mermaid
stateDiagram-v2
    [*] --> MAIN_MENU
    MAIN_MENU --> CUTSCENE : Jogar (introducao)
    CUTSCENE --> BAR_MAP : Fim / Pular (proxima_cena = bar_map)
    CUTSCENE --> TRUCO : Fim / Pular (next_state = TRUCO)
    CUTSCENE --> VICTORY : desafio_final_vitoria
    CUTSCENE --> DEFEAT : desafio_final_derrota

    BAR_MAP --> INVENTORY : Tecla I / Botão HUD
    INVENTORY --> BAR_MAP : Esc
    BAR_MAP --> CUTSCENE : Interagir (Mesa / Boss / NPC Bêbado)

    TRUCO --> BAR_MAP : Esc (quando veio de CUTSCENE)
    VICTORY --> MAIN_MENU : Voltar ao Menu
    VICTORY --> CUTSCENE : Jogar Novamente (introducao)
    DEFEAT --> MAIN_MENU : Voltar ao Menu
    DEFEAT --> CUTSCENE : Jogar Novamente (introducao)
```

---

## 📎 Conexões
- Usado por: [[Loop Principal e Entrada]] · [[Menu Principal e Telas Finais]] · [[Mapa do Bar]] · [[Cena de Diálogos]] · [[Mesa de Truco (UI)]]
- Compartilha: [[Estado Global da Campanha]] · [[Sistema de Áudio]]
