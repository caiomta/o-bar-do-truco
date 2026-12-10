---
title: Arquitetura Geral
aliases:
  - Arquitetura
  - Camadas do Projeto
tags:
  - arquitetura
  - visao-geral
branch: main
commit: 455756c
---

# 🏛️ Arquitetura Geral

> [!abstract] Resumo
> O repositório é organizado em camadas bem separadas com **baixo acoplamento** entre lógica pura de negócio (`core/`, `data/`) e camada de apresentação/Pygame (`scenes/`, `ui/`), mediadas por contratos explícitos (`Protocol` e `ABC`) e snapshots imutáveis (`@dataclass(frozen=True)`).

Parte de [[00 - Índice (MOC)]].

---

## 📂 Estrutura de Diretórios na `main`

| Pasta / Arquivo | Responsabilidade Principal | Notas Relacionadas |
| --- | --- | --- |
| `main.py` | Ponto de entrada, inicialização do Pygame, loop principal (60 FPS) e sincronização de áudio | [[Loop Principal e Entrada]] |
| `core/` | Configurações globais, estado da campanha, inventário e áudio | [[Estado Global da Campanha]], [[Inventário e Hooks de Itens]], [[Sistema de Áudio]] |
| `core/truco/` | Domínio puro de Truco Paulista 2v2: cartas, baralho, regras, apostas, motor e IA | [[Motor de Truco (MOC)]] |
| `data/` | Catálogos estáticos de itens, mesas/jogadores e roteiros JSON de diálogos | [[Catálogo de Mesas e Elenco]], [[Itens Coletáveis]], [[Sistema de Diálogos e Roteiros]] |
| `scenes/` | Máquina de estados finitos (`SceneManager`) e telas concretas do jogo | [[Máquina de Estados de Cenas]], [[Mapa do Bar]], [[Cena de Diálogos]], [[Mesa de Truco (UI)]] |
| `ui/` | Paleta de cores, carregador de assets com fallback, pixel art procedural e indicador de mute | [[Tema Visual e Assets]], [[Pixel Art, Cartas e Pipeline]] |
| `tools/` | Script CLI de exportação de pixel art procedural para `.png` | [[Pixel Art, Cartas e Pipeline]] |
| `assets/` | Recursos binários de áudio (`.wav`) e imagens (`.png`) | [[Sistema de Áudio]], [[Pixel Art, Cartas e Pipeline]] |
| `.github/workflows/` | Pipeline de CI para validação de lint e formatação com Ruff | [[Setup, Lint e CI]] |

---

## 🔗 Grafo de Dependências entre Pacotes

```mermaid
graph TD
    MAIN["main.py"] --> CORE_SET["core/settings.py"]
    MAIN --> CORE_GS["core/game_state.py"]
    MAIN --> CORE_AUD["core/audio.py"]
    MAIN --> SCENES["scenes/*"]
    MAIN --> UI_MUTE["ui/mute_indicator.py"]

    SCENES --> CORE_SET
    SCENES --> CORE_GS
    SCENES --> CORE_AUD
    SCENES --> TRUCO["core/truco/*"]
    SCENES --> DATA["data/*"]
    SCENES --> UI["ui/*"]

    CORE_GS --> CORE_INV["core/inventory.py"]
    CORE_GS --> DATA_ITEMS["data/items.py"]
    CORE_INV --> DATA_ITEMS
    CORE_AUD --> CORE_AUD_CFG["core/audio_config.py"]

    TRUCO --> CORE_INV
    TRUCO --> DATA_ITEMS
    TRUCO --> DATA_TABLES["data/tables.py"]
    DATA_TABLES --> TRUCO

    UI --> TRUCO_CARDS["core/truco/cards.py"]
    TOOLS["tools/gerar_arte.py"] --> UI
    TOOLS --> TRUCO_CARDS
```

> [!tip] Destaque arquitetural: isolamento do motor de Truco
> O pacote `core/truco/` **não importa `pygame`** em nenhum arquivo. Toda a lógica de cartas, baralho, regras, apostas, motor e política de bots é Python puro, facilitando testes determinísticos (com injeção de `random.Random` e `Deck`).

---

## 🧩 Padrões de Projeto Adotados

1. **Finite State Machine (FSM) com Lazy Instantiation**
   - Em [[Máquina de Estados de Cenas]], `SceneManager` registra fábricas (`SceneFactory`) por `SceneState`, instancia cada cena sob demanda e reutiliza a instância em cache entre transições.
2. **Snapshots Imutáveis (`frozen=True`)**
   - `MatchState`, `RoundState`, `PlayerState`, `BetState`, `TeamScores`, `BotState`, `BotDecision`, `Card`, `PlayedCard`, `EffectResult`, `DialogueScript`, `DialogueLine` e `TableConfig` são imutáveis. Alterações no motor usam `dataclasses.replace(...)`.
3. **Programação por Contratos (`Protocol` / `ABC`)**
   - `Deck`, `TrucoEngine`, `BotPolicy` (`@runtime_checkable Protocol`), `TrucoEffectHooks` (`Protocol`) e `Scene` (`ABC`) desacoplam implementações de consumidores.
4. **Injeção de Dependências**
   - `PaulistaDeck(rng=...)`, `TrucoBotPolicy(rng=...)`, `PaulistaTrucoEngine(deck=..., players=..., initial_scores=...)`, `SceneManager(game_state=...)`, `AssetLoader(root=...)`, `AudioManager(base_path=...)` e `load_dialogue(..., folder=...)` permitem sobrescrever dependências em testes.
5. **Fallback Seguro em Camadas (Graceful Degradation)**
   - [[Tema Visual e Assets]]: `.png` em disco → pixel art procedural em código → quadriculado magenta de emergência.
   - [[Sistema de Áudio]]: se o `pygame.mixer` falhar ao inicializar (ex.: ambiente headless), `AudioManager` entra em modo silencioso (`enabled = False`) sem quebrar o loop.
   - [[Cena de Diálogos]] e [[Mesa de Truco (UI)]]: se não houver retrato de personagem, gera avatar colorido determinístico (via `zlib.crc32`) com iniciais.

---

## 📎 Conexões
- Anterior: [[00 - Índice (MOC)]]
- Próximos: [[Loop Principal e Entrada]] · [[Máquina de Estados de Cenas]] · [[Motor de Truco (MOC)]]
