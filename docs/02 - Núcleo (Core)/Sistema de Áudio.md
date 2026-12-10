---
title: Sistema de Áudio
aliases:
  - AudioManager
  - Trilhas e SFX
  - MuteIndicator
tags:
  - core
  - audio
  - ui
source_files:
  - core/audio.py
  - core/audio_config.py
  - ui/mute_indicator.py
branch: main
commit: 455756c
---

# 🔊 Sistema de Áudio

> [!abstract] Resumo
> O sistema de áudio encapsula `pygame.mixer` com degradação graciosa (nunca interrompe o jogo se não houver dispositivo de som ou arquivo ausente), gerencia 3 trilhas musicais e 7 efeitos sonoros em `.wav`, e fornece atalho global de mute (`M`) com badge visual em cache.

Parte de [[Arquitetura Geral]] · Índice: [[00 - Índice (MOC)]].

---

## ⚙️ Configuração (`core/audio_config.py`)

### Volumes Padrão
- `MUSIC_VOLUME = 0.30`
- `SFX_VOLUME = 0.65`

### Catálogo de Trilhas (`MUSIC_FILES`)

| Chave | Arquivo | Onde toca (via [[Loop Principal e Entrada]]) |
| --- | --- | --- |
| `'menu'` | `assets/audio/music/menu.wav` | `MAIN_MENU`, `VICTORY`, `DEFEAT` |
| `'bar'` | `assets/audio/music/bar.wav` | `BAR_MAP`, `CUTSCENE`, `INVENTORY` e `TRUCO` (mesas 1–3) |
| `'final'` | `assets/audio/music/final.wav` | `TRUCO` quando `game_state.is_boss_unlocked == True` |

### Catálogo de Efeitos Sonoros (`SFX_FILES`)

| Chave | Arquivo | Gatilho Atual na `main` |
| --- | --- | --- |
| `'card'` | `assets/audio/sfx/card.wav` | Disponível via `manager.audio.play_sfx('card')` (para integração na mesa de truco) |
| `'truco'` | `assets/audio/sfx/truco.wav` | Disponível via `manager.audio.play_sfx('truco')` |
| `'signal'` | `assets/audio/sfx/signal.wav` | Disponível via `manager.audio.play_sfx('signal')` |
| `'coin'` | `assets/audio/sfx/coin.wav` | Automático em `_sync_audio` quando `game_state.coins` aumenta |
| `'collect'` | `assets/audio/sfx/collect.wav` | Automático em `_sync_audio` quando `game_state.inventory.count` aumenta |
| `'victory'` | `assets/audio/sfx/victory.wav` | Automático em `_sync_audio` ao entrar em `SceneState.VICTORY` |
| `'defeat'` | `assets/audio/sfx/defeat.wav` | Automático em `_sync_audio` ao entrar em `SceneState.DEFEAT` |

---

## 🎛️ Classe `AudioManager` (`core/audio.py`)

### Inicialização Tolerante a Falhas
- Recebe `base_path` opcional (padrão: raiz do projeto `Path(__file__).resolve().parents[1]`).
- Inicializa `pygame.mixer.init()` se ainda não estiver ativo.
- Em caso de `pygame.error`, `OSError`, `RuntimeError` ou `ValueError`, define `self.enabled = False` e registra apenas diagnóstico no console (`[AudioManager] Áudio desativado: ...`).
- Carrega antecipadamente todos os `SFX_FILES` em `self._sounds: dict[str, pygame.mixer.Sound]`, ignorando arquivos ausentes ou inválidos.

### API Pública
- `play_music(scene: str, loops: int = -1, fade_ms: int = 700) -> None`
  - Evita reiniciar a trilha se `self.current_music == scene` e `pygame.mixer.music.get_busy()`.
  - Aplica `set_volume(0.0 if self.muted else self.music_volume)` **antes** de `play()` para evitar estalos quando o jogo está mutado.
- `stop_music(fade_ms: int = 500) -> None` — encerra a música com fade-out e zera `current_music`.
- `play_sfx(name: str) -> None` — no-op se desabilitado, mutado ou nome inexistente.
- `toggle_mute() -> bool` — alterna `self.muted`, zera/restaura volume da música e chama `pygame.mixer.stop()` ao mutar para cortar imediatamente efeitos longos (ex.: vitória/derrota).
- `handle_event(event: pygame.event.Event) -> bool` — trata a tecla global `M` (`pygame.K_m`).
- `set_music_volume(volume: float)` / `set_sfx_volume(volume: float)` — limita (`clamp`) o valor para `[0.0, 1.0]`.
- `shutdown() -> None` — para a música antes de `pygame.quit()`.

---

## 🔇 Indicador Visual de Mute (`ui/mute_indicator.py`)

A classe `MuteIndicator` renderiza um badge semitransparente no **canto inferior direito** (`bottomright=(width - 4, height - 6)`) sempre que `audio.muted == True` em [[Loop Principal e Entrada]]:

- Texto fixo: `MUTE_INDICATOR_TEXT = 'Som desligado [M]'`.
- Fonte: Arial 16 negrito, cor `COLOR_TEXT` sobre fundo `COLOR_HUD_BG` (de [[Tema Visual e Assets]]) com `border_radius=6`.
- **Cache lazy**: a superfície `self._badge` é construída apenas uma vez no primeiro `draw()`.

---

## 📎 Conexões
- Orquestrado por: [[Loop Principal e Entrada]] · [[Máquina de Estados de Cenas]]
- Relacionados: [[Tema Visual e Assets]] · [[Estado Global da Campanha]] · [[Pontos de Atenção e Roadmap]]
