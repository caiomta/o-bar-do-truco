---
title: Pontos de Atenção e Roadmap
aliases:
  - Lacunas na main
  - Roadmap
  - Pendências Técnicas
tags:
  - engenharia
  - roadmap
  - pendencias
branch: main
commit: 455756c
---

# 🧭 Pontos de Atenção e Roadmap (Snapshot `main`)

> [!abstract] Resumo
> Levantamento objetivo das lacunas de integração, pendências e divergências encontradas diretamente no código-fonte da branch `main` (`origin/main`, commit `455756c`). Útil como checklist para os próximos PRs.

Parte de [[00 - Índice (MOC)]] · Relacionado a [[Arquitetura Geral]] e [[Setup, Lint e CI]].

---

## 🔴 Integrações de Gameplay Ainda Pendentes na `main`

### 1. Turnos, Controles, Bots e Fim de Partida em `TrucoScene` (Issues `#20` e `#21`)
- **Estado atual**: em [[Mesa de Truco (UI)]] (`scenes/truco_match.py`), a cena apenas **desenha** o `MatchState` e volta ao mapa com `Esc`.
- **O que já existe pronto no núcleo**:
  - [[Motor Paulista 2v2|PaulistaTrucoEngine]] com jogadas, apostas, Mão de 11, Mão de Ferro, sinais e hooks dos 3 itens.
  - [[IA dos Bots e Sinais|TrucoBotPolicy]] pronta para decidir jogadas, respostas de truco, Mão de 11 e falas.
  - [[Sistema de Áudio|SFX]] `'card'`, `'truco'` e `'signal'` já carregados e acessíveis via `self.manager.audio.play_sfx(...)`.
  - [[Sistema de Diálogos e Roteiros|8 roteiros pós-partida]] (`mesa_1..3_vitoria/derrota`, `desafio_final_vitoria/derrota`) já escritos e validados.
- **O que falta conectar**:
  - Clique nas cartas do Gartô (`engine.play_card`), botões de Truco/Aceitar/Correr/Subir e decisão de Mão de 11.
  - Disparo temporizado de `TrucoBotPolicy.decide()` + `engine.apply_bot_decision()` respeitando `showing_trick_result`.
  - Painel de envio de `PartnerSignal` (`engine.send_signal`) e exibição de balões de fala (`bot_state.last_speech`).
  - Ativação de itens do `game_state.inventory.use_item(..., engine, ...)` durante a partida.
  - Ao atingir `MatchPhase.MATCH_FINISHED`: acionar a cutscene de vitória/derrota correspondente e devolver `{'won': True, 'table_id': ...}` para `BarMapScene` (ou encaminhar para `VICTORY` / `DEFEAT` no Boss).

### 2. Tela de Inventário ainda em Placeholder (Issue `#18`)
- Em [[Loop Principal e Entrada]] (`main.py`), `SceneState.INVENTORY` ainda está registrado com `PlaceholderScene(m, title='Inventário (Placeholder)')`.
- A lógica completa de [[Inventário e Hooks de Itens|Inventory]] e os ícones de `assets/items/` (`xray_glasses.png`, `house_cachaca.png`, `marked_deck.png`, `coin_*.png`) já estão prontos.

---

## 🟡 Divergências e Polimentos Identificados

### 3. Elenco em `data/tables.py` vs. Diálogos e Retratos
- Conforme documentado em [[Catálogo de Mesas e Elenco]]:
  - `data/tables.py` ainda usa nomes placeholder (*Zé da Mesa, Chico Blefe, Tico Pinga, Dona Lúcia, Seu Valdir, Mané Copas, Garçom Cascudo* e *Parceiro* genérico).
  - `data/dialogues/*.json` e `assets/portraits/*.png` já trazem o elenco oficial (*Fernanda, Zé Vinicius, Natalia, D'Arby, Lucas, Williana, Tsuneide, Seu Madrugada, Tirion, Caio, Deadpinga*).
- Alinhar os `player_id`s e nomes em `data/tables.py` com os nomes dos retratos fará `TrucoScene._portrait()` exibir automaticamente os retratos de pixel art na mesa sem precisar de mapeamentos extras.

### 4. Assets Criados mas Ainda Não Aplicados no Mapa
- `vip_carpet` e `vip_rope` existem em `ui/pixel_art.py` e `assets/sprites/`, mas não estão posicionados no grid `BAR_LAYOUT` de [[Mapa do Bar]].
- `COIN_BY_TABLE` em `ui/pixel_art.py` (`coin_bronze`, `coin_silver`, `coin_gold`) está pronto mas ainda não renderizado graficamente na HUD de [[Mapa do Bar]] (que exibe texto `Moedas: X/3`).

### 5. `README.md` com Placeholders
- As tabelas **As mesas** (`<adversários>`, `<descrição>`) e **Coletáveis** (`<Item 1>`, `<efeito>`) e o checklist de requisitos em `README.md` ainda contêm placeholders e caixas desmarcadas, embora os sistemas já estejam implementados na `main`.

### 6. Suíte de Testes Automatizados
- Apesar de toda a arquitetura ter sido desenhada com excelente testabilidade (injeção de `rng`, `Deck`, `root`, `folder`, `base_path`, `Protocol`s e snapshots imutáveis), a branch `main` não possui diretório `tests/` nem execução de testes no GitHub Actions ([[Setup, Lint e CI]]).

---

## ✅ Checklist de Requisitos do Projeto (Estado na `main`)

| Requisito (`README.md`) | Situação na `main` (`455756c`) | Referência |
| --- | --- | --- |
| Ambiente 2D interativo | ✅ Implementado (`BarMapScene`, `DialogueScene`, `TrucoScene`) | [[Mapa do Bar]] |
| Personagem controlado pelo usuário | ✅ Implementado (Gartô com WASD/Setas + Point-and-Click) | [[Mapa do Bar]] |
| No mínimo 3 tipos distintos de coletáveis | ✅ Implementado (Óculos de Raio-X, Cachaça da Casa, Baralho Marcado) | [[Itens Coletáveis]] |
| Contador de itens coletados por tipo | ✅ Exibido na barra HUD superior do mapa | [[Mapa do Bar]] |
| Código estruturado com Orientação a Objetos | ✅ Classes, herança (`Scene`, `OptionsScene`, `Obstacle`/`Interactable`), protocolos e encapsulamento | [[Arquitetura Geral]] |
| Desenvolvido exclusivamente em Python | ✅ 100% Python 3.12 + Pygame-CE | [[Setup, Lint e CI]] |

---

## 📎 Conexões
- Voltar ao hub: [[00 - Índice (MOC)]]
- Relacionados: [[Mesa de Truco (UI)]] · [[Catálogo de Mesas e Elenco]] · [[Menu Principal e Telas Finais]] · [[Setup, Lint e CI]]
