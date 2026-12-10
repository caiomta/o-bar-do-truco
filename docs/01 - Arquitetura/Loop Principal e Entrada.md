---
title: Loop Principal e Entrada
aliases:
  - main.py
  - Configurações Globais
  - Game Loop
tags:
  - arquitetura
  - entrada
  - core/settings
source_files:
  - main.py
  - core/settings.py
branch: main
commit: 455756c
---

# ▶️ Loop Principal e Entrada

> [!abstract] Resumo
> `main.py` é o orquestrador de execução do jogo: inicializa o Pygame, monta o [[Máquina de Estados de Cenas|SceneManager]] com todas as cenas registradas, conecta o [[Sistema de Áudio|AudioManager]] e executa o loop principal a 60 FPS.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## ⚙️ Configurações Globais (`core/settings.py`)

| Constante | Valor | Uso |
| --- | --- | --- |
| `SCREEN_WIDTH` | `1280` | Largura da janela em pixels |
| `SCREEN_HEIGHT` | `720` | Altura da janela em pixels |
| `FPS` | `60` | Taxa alvo do loop (`clock.tick(FPS)`) |
| `TITLE` | `'O Bar do Truco'` | Título da janela Pygame |
| `TILE_SIZE` | `64` | Tamanho dos tiles do grid 20×11 (`1280 × 704` px) em [[Mapa do Bar]] |
| `PLAYER_SPEED` | `300` | Velocidade do protagonista Gartô em pixels/segundo (multiplicada por `dt`) |

---

## 🏗️ Registro de Cenas (`_build_scene_manager`)

A função `_build_scene_manager(game_state: GameState)` registra todos os 7 estados oficiais de `SceneState`:

| `SceneState` | Fábrica / Classe Registrada | Nota |
| --- | --- | --- |
| `MAIN_MENU` | `MainMenuScene` | [[Menu Principal e Telas Finais]] |
| `BAR_MAP` | `BarMapScene` | [[Mapa do Bar]] |
| `CUTSCENE` | `DialogueScene` | [[Cena de Diálogos]] |
| `TRUCO` | `TrucoScene` | [[Mesa de Truco (UI)]] |
| `INVENTORY` | `PlaceholderScene(m, title='Inventário (Placeholder)')` | [[Menu Principal e Telas Finais]] · [[Pontos de Atenção e Roadmap]] |
| `VICTORY` | `EndScreenScene` | [[Menu Principal e Telas Finais]] |
| `DEFEAT` | `EndScreenScene` | [[Menu Principal e Telas Finais]] |

Além disso, `main()` injeta `manager.audio = audio` para que qualquer cena possa disparar SFX sob demanda via `self.manager.audio.play_sfx(...)`.

---

## 🎵 Sincronização Automática de Áudio (`_sync_audio`)

Em vez de espalhar chamadas de trilha musical por cada cena, `main.py` observa mudanças de estado a cada quadro através da tupla `last = (last_state, last_coins, last_items)`:

### Mapa de Trilhas (`SCENE_MUSIC`) e Efeitos (`SCENE_SFX`)

| `SceneState` | Trilha padrão | Regra Especial / SFX ao Entrar |
| --- | --- | --- |
| `MAIN_MENU` | `'menu'` | — |
| `BAR_MAP` | `'bar'` | — |
| `CUTSCENE` | `'bar'` | — |
| `TRUCO` | `'bar'` | Se `game_state.is_boss_unlocked == True`, troca para `'final'` |
| `INVENTORY` | `'bar'` | — |
| `VICTORY` | `'menu'` | Dispara SFX `'victory'` |
| `DEFEAT` | `'menu'` | Dispara SFX `'defeat'` |

### Eventos de Progresso Observados por Frame
- `game_state.coins > last_coins` → dispara `audio.play_sfx('coin')`.
- `game_state.inventory.count > last_items` → dispara `audio.play_sfx('collect')`.

> [!warning] Detalhe sutil sobre a música `'final'`
> A condição em `main.py` verifica `state is SceneState.TRUCO and game_state.is_boss_unlocked`. Como as 3 mesas preliminares já foram vencidas quando `is_boss_unlocked` é `True`, a única mesa jogável restante no mapa é o Boss (`boss_ovudo`), garantindo que o confronto final toque `final.wav`.

---

## 🔁 Ordem de Execução por Quadro (`main()`)

```mermaid
sequenceDiagram
    participant Loop as main()
    participant Audio as AudioManager
    participant SM as SceneManager
    participant Mute as MuteIndicator

    Note over Loop: pygame.init() → display 1280x720 → MAIN_MENU
    loop Enquanto running == True
        Loop->>Loop: dt = clock.tick(60) / 1000.0
        Loop->>Loop: events = pygame.event.get()
        loop Para cada event
            Loop->>Loop: Verifica pygame.QUIT
            Loop->>Audio: audio.handle_event(event) [Tecla M]
        end
        Loop->>SM: manager.handle_events(events)
        Loop->>SM: manager.update(dt)
        Loop->>Audio: _sync_audio(audio, manager, game_state, last_audio)
        Loop->>SM: manager.draw(screen)
        opt audio.muted == True
            Loop->>Mute: mute_indicator.draw(screen)
        end
        Loop->>Loop: pygame.display.flip()
    end
    Loop->>Audio: audio.shutdown()
    Loop->>Loop: pygame.quit()
```

---

## 📎 Conexões
- Relacionados: [[Arquitetura Geral]] · [[Máquina de Estados de Cenas]] · [[Sistema de Áudio]] · [[Estado Global da Campanha]]
