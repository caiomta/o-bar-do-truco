---
title: Menu Principal e Telas Finais
aliases:
  - MainMenuScene
  - OptionsScene
  - EndScreenScene
  - PlaceholderScene
tags:
  - scenes
  - menu
  - telas-finais
source_files:
  - scenes/main_menu.py
  - scenes/end_screen.py
  - scenes/placeholders.py
branch: main
commit: 455756c
---

# 🏠 Menu Principal, Telas Finais e Placeholder

> [!abstract] Resumo
> Conjunto de cenas de navegação e controle de campanha baseadas em botões: `OptionsScene` (classe reutilizável), `MainMenuScene` (menu inicial + tela de controles), `EndScreenScene` (telas de vitória e derrota) e `PlaceholderScene` (usada atualmente para `SceneState.INVENTORY`).

Parte de [[Máquina de Estados de Cenas]] · Índice: [[00 - Índice (MOC)]].

---

## 🧩 Classe Base `OptionsScene` (`scenes/main_menu.py`)

Fornece a estrutura comum para telas estáticas com título, subtítulo/linhas descritivas e botões navegáveis:

- **Layout**: botões centralizados (`460 × 64` px, espaçamento vertical `82` px a partir de `y = 330`).
- **Controles**:
  - `↑` / `↓`: alternam `self.selected` com wrap-around.
  - `Enter` / `KP_Enter`: executam o callback da opção selecionada.
  - Mouse (`MOUSEMOTION` / clique esquerdo): atualiza hover/seleção e aciona o callback.
- **`start_campaign()`**: método compartilhado que executa `self.game_state.reset()` ([[Estado Global da Campanha]]) e transita para `SceneState.CUTSCENE` com `{'dialogue_id': 'introducao'}` ([[Sistema de Diálogos e Roteiros]]).

---

## 🚪 `MainMenuScene` (`scenes/main_menu.py`)

Registrada em `SceneState.MAIN_MENU` em [[Loop Principal e Entrada]]:

| Opção | Ação |
| --- | --- |
| **Jogar** | `self.start_campaign()` → reseta `GameState` e inicia a cutscene `introducao` |
| **Controles / Como Jogar** | Alterna a própria cena (`_showing_controls = True`) exibindo o resumo de controles de mapa, interação, inventário e diálogos; botão **Voltar** ou tecla `Esc` retornam ao menu |
| **Sair** | Posta `pygame.event.Event(pygame.QUIT)` para encerramento limpo no loop principal |

---

## 🏆 `EndScreenScene` (`scenes/end_screen.py`)

Herda de `OptionsScene` e é registrada **tanto para `SceneState.VICTORY` quanto para `SceneState.DEFEAT`**, diferenciando o conteúdo em `on_enter()` pela leitura de `self.manager.current_state`:

| Estado | Título | Subtítulo | SFX automático ([[Sistema de Áudio]]) |
| --- | --- | --- | --- |
| `SceneState.VICTORY` | `'Vitória'` | `'O Perdão Limpo - Dívida de R$ 5.000 Rasgada!'` | `'victory'` |
| `SceneState.DEFEAT` | `'Derrota'` | `'O Cafajeste de Quinta Categoria - Fim da Linha no Balcão'` | `'defeat'` |

### Opções Disponíveis
1. **Jogar Novamente** → `self.start_campaign()` (reseta progresso e abre `introducao`).
2. **Voltar ao Menu Inicial** → `self.manager.change_scene(SceneState.MAIN_MENU)`.

---

## 🚧 `PlaceholderScene` (`scenes/placeholders.py`)

Cena auxiliar para estados ainda sem tela definitiva. Na branch `main` (`455756c`), é usada apenas em:
- `SceneState.INVENTORY`: `PlaceholderScene(m, title='Inventário (Placeholder)')`.

### Comportamento
- Exibe o título, o dicionário `self._context` recebido em `on_enter()` e dicas de teclas.
- `Esc`: retorna à cena anterior (se `previous_state is SceneState.CUTSCENE`, vai direto para `SceneState.BAR_MAP`; caso contrário chama `manager.go_back()`).
- `Enter`: transita para `self._next_state` caso tenha sido configurado.

---

## 📎 Conexões
- Relacionados: [[Máquina de Estados de Cenas]] · [[Loop Principal e Entrada]] · [[Estado Global da Campanha]] · [[Cena de Diálogos]] · [[Pontos de Atenção e Roadmap]]
