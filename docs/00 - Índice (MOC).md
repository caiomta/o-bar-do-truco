---
title: O Bar do Truco — Índice (MOC)
aliases:
  - Índice
  - Home
  - MOC
tags:
  - moc
  - indice
  - projeto/o-bar-do-truco
branch: main
commit: 455756c
---

# 🃏 O Bar do Truco — Documentação Técnica

> [!abstract] Sobre este Vault
> Documentação modular em Markdown para **Obsidian** do repositório **O Bar do Truco**, analisada sobre a branch `main` (`origin/main`, commit `455756c`). Todas as notas estão interconectadas por `[[wikilinks]]` para navegação direta e visualização no *Graph View*.

**O Bar do Truco** é um jogo 2D em **Python 3.12** e **Pygame-CE**, estruturado com **Orientação a Objetos**. O jogador controla **Gartô Baleno**, que precisa vencer **3 mesas preliminares** de Truco Paulista 2v2 no salão do bar (coletando moedas e itens especiais) para desafiar o dono do bar, **Sr. Ovudo Dumpty**, e quitar uma dívida de **R$ 5.000**.

---

## 🗺️ Mapa de Conteúdo (MOC)

### 1. Arquitetura e Fluxo
- [[Arquitetura Geral]] — Visão em camadas, responsabilidades de cada pacote e grafo de dependências.
- [[Loop Principal e Entrada]] — `main.py`, configurações em `core/settings.py`, registro de cenas e sincronização de áudio.
- [[Máquina de Estados de Cenas]] — Contrato `Scene`, FSM `SceneManager` e tabela completa de transições entre estados.

### 2. Núcleo (`core/`)
- [[Estado Global da Campanha]] — `GameState`: progresso de mesas vencidas, moedas, desbloqueio do Boss e reinício da campanha.
- [[Inventário e Hooks de Itens]] — `Inventory`, contrato `TrucoEffectHooks` e ciclo de consumo via `EffectResult`.
- [[Sistema de Áudio]] — `AudioManager`, catálogo de trilhas/SFX, tolerância a falhas de mixer e atalho global de mute (`M`).

### 3. Motor de Truco Paulista (`core/truco/`)
- [[Motor de Truco (MOC)]] — Índice e visão integrada do domínio de Truco Paulista 2v2.
- [[Cartas, Baralho e Regras]] — Baralho limpo de 40 cartas, manilha circular, hierarquia de naipes e desempate oficial.
- [[Estados e Apostas]] — Snapshots imutáveis (`MatchState`, `RoundState`, `BetState`), `BetManager` (1/3/6/9/12), Mão de 11 e Mão de Ferro.
- [[Motor Paulista 2v2]] — Protocolo `TrucoEngine` e implementação oficial `PaulistaTrucoEngine` (jogadas, vazas, itens e sinais).
- [[IA dos Bots e Sinais]] — `BotPolicy`, `TrucoBotPolicy`, papéis (`PARTNER`, `OPPONENT`, `BOSS`), sinais táticos e heurísticas de blefe.

### 4. Cenas (`scenes/`)
- [[Menu Principal e Telas Finais]] — `OptionsScene`, `MainMenuScene`, `EndScreenScene` e `PlaceholderScene`.
- [[Mapa do Bar]] — `BarMapScene`, grid 20×11, movimentação híbrida (teclado + clique), colisões, HUD e progressão por moedas.
- [[Cena de Diálogos]] — `DialogueScene`, layout responsivo, quebra/truncamento de texto, retratos com fallback e roteamento de saída.
- [[Mesa de Truco (UI)]] — `TrucoScene`, layout 1280×720, detecção de fim de vaza (`detect_trick_result`) e pontos de extensão.

### 5. Dados e Narrativa (`data/`)
- [[Catálogo de Mesas e Elenco]] — `TableConfig`, `build_table_players`, parâmetros de blefe e comparação com o elenco dos diálogos.
- [[Itens Coletáveis]] — `Item`, `EffectType` e catálogo oficial dos 3 coletáveis de uso único.
- [[Sistema de Diálogos e Roteiros]] — `dialogue_loader.py`, esquema JSON validado e catálogo completo dos 15 roteiros.

### 6. Interface, Arte e Assets (`ui/`, `tools/`, `assets/`)
- [[Tema Visual e Assets]] — Paleta centralizada em `ui/theme.py` e `AssetLoader` com fallback em 3 camadas.
- [[Pixel Art, Cartas e Pipeline]] — Arte procedural em código (`pixel_art.py`, `card_art.py`), exportador `tools/gerar_arte.py` e inventário de `assets/`.

### 7. Engenharia e Projeto
- [[Setup, Lint e CI]] — Python 3.12, dependências (`pygame-ce`, `ruff`), regras de lint/formatação e workflow do GitHub Actions.
- [[Pontos de Atenção e Roadmap]] — Estado atual na `main`, lacunas de integração identificadas e itens em aberto.
- [[ideia|GDD Inicial (ideia.md)]] — Documento conceitual original do projeto preservado na branch órfã `docs`.

---

## 🔄 Fluxo Macro do Jogo

```mermaid
flowchart LR
    MENU["MAIN_MENU\n(MainMenuScene)"] -->|Jogar| INTRO["CUTSCENE\nintroducao"]
    INTRO --> MAP["BAR_MAP\n(BarMapScene)"]
    MAP -->|Tecla I / Botão| INV["INVENTORY\n(PlaceholderScene)"]
    INV -->|Esc| MAP
    MAP -->|NPC Bêbado| NPC["CUTSCENE\nnpc_bebado"]
    NPC --> MAP
    MAP -->|Boss < 3 moedas| LOCK["CUTSCENE\nboss_bloqueado"]
    LOCK --> MAP
    MAP -->|Mesa 1..3 ou Boss liberado| PRE["CUTSCENE\nmesa_X / desafio_final"]
    PRE --> TRUCO["TRUCO\n(TrucoScene)"]
    TRUCO -->|Esc / Retorno| MAP
    TRUCO -.->|Pós-Boss Vitória| V_CUT["CUTSCENE\ndesafio_final_vitoria"]
    V_CUT --> VICTORY["VICTORY\n(EndScreenScene)"]
    TRUCO -.->|Pós-Boss Derrota| D_CUT["CUTSCENE\ndesafio_final_derrota"]
    D_CUT --> DEFEAT["DEFEAT\n(EndScreenScene)"]
    VICTORY -->|Menu / Jogar novamente| MENU
    DEFEAT -->|Menu / Jogar novamente| MENU
```

> [!note] Transições tracejadas
> Na branch `main` (`455756c`), `TrucoScene` renderiza o `MatchState` e retorna ao mapa via `Esc`; o fluxo interativo completo de turnos, apostas, fim de partida e chamada automática às cutscenes `*_vitoria` / `*_derrota` está descrito em [[Mesa de Truco (UI)]] e [[Pontos de Atenção e Roadmap]].

---

## 👥 Equipe do Projeto

| Nome | Login |
| --- | --- |
| Caio Manoel Tenório de Araújo | `cmta` |
| José Vinícius Albino | `jva2` |
| Lucas de Oliveira Bernardino | `lob` |
| Maria Fernanda Soares dos Santos | `mfss` |
| Natália Santos Bourbon de Oliveira | `nsbo` |
| Williana Beatriz Gomes dos Santos | `wbgs` |
