---
title: Catálogo de Mesas e Elenco
aliases:
  - data/tables.py
  - TableConfig
  - Personagens e Mesas
tags:
  - data
  - mesas
  - elenco
  - narrativa
source_files:
  - data/tables.py
  - data/dialogues/*.json
branch: main
commit: 455756c
---

# 🪑 Catálogo de Mesas e Elenco

> [!abstract] Resumo
> `data/tables.py` define `TableConfig`, o catálogo `TABLE_CONFIGS` das 4 mesas jogáveis (`mesa_1`, `mesa_2`, `mesa_3`, `boss_ovudo`) e a fábrica `build_table_players()`, que instancia os 4 `PlayerState` em sentido anti-horário com papéis, tendências de blefe e pools de falas para [[Motor Paulista 2v2]] e [[IA dos Bots e Sinais]].

Parte de [[00 - Índice (MOC)]] · Relacionado a [[Sistema de Diálogos e Roteiros]] e [[Itens Coletáveis]].

---

## ⚙️ Configuração Técnica das Mesas (`data/tables.py`)

### Ordem dos Assentos em `build_table_players(table_id)`
Os 4 jogadores são criados em sentido anti-horário (ordem dos turnos em `PaulistaTrucoEngine`):
1. **`BOTTOM`** — `player_id='garto'`, `'Gartô'`, `TEAM_A`, humano (`bot_state=None`)
2. **`RIGHT`** — `rival_1`, `TEAM_B`, bot (`OPPONENT` ou `BOSS`)
3. **`TOP`** — `player_id='partner'`, `TEAM_A`, bot (`BotRole.PARTNER`)
4. **`LEFT`** — `rival_2`, `TEAM_B`, bot (`OPPONENT`)

### Tabela Completa de `TABLE_CONFIGS` na `main` (`455756c`)

| `table_id` | Nº | Título | Parceiro (`bluff`) | Rival 1 (`role`, `bluff`) | Rival 2 (`role`, `bluff`) | Boss? | Recompensa |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `mesa_1` | `1` | Mesa 1 - Zé da Mesa & Chico Blefe | Parceiro (`0.15`) | Zé da Mesa (`OPPONENT`, `0.35`) | Chico Blefe (`OPPONENT`, `0.60`) | Não | `xray_glasses` |
| `mesa_2` | `2` | Mesa 2 - Bêbados do Balcão | Parceiro (`0.20`) | Tico Pinga (`OPPONENT`, `0.45`) | Dona Lúcia (`OPPONENT`, `0.25`) | Não | `house_cachaca` |
| `mesa_3` | `3` | Mesa 3 - Veteranos da Sinuca | Parceiro (`0.25`) | Seu Valdir (`OPPONENT`, `0.50`) | Mané Copas (`OPPONENT`, `0.40`) | Não | `marked_deck` |
| `boss_ovudo` | `None` | Desafio Final - Sr. Ovudo Dumpty | Parceiro (`0.20`) | Sr. Ovudo Dumpty (`BOSS`, `0.65`) | Garçom Cascudo (`OPPONENT`, `0.45`) | **Sim** | `None` (Perdão da dívida) |

---

## 🎭 Elenco Narrativo Real (Diálogos + Retratos em `assets/portraits/`)

Nos roteiros JSON de [[Sistema de Diálogos e Roteiros]] e na pixel art de [[Pixel Art, Cartas e Pipeline]], o elenco definitivo do jogo é composto por paródias e homenagens à equipe do projeto:

| Mesa / Confronto | Parceiro de Gartô (Dupla A) | Adversários (Dupla B) | Moeda + Item |
| --- | --- | --- | --- |
| **Mesa 1** (`mesa_1.json`) | **Fernanda** (`fernanda`) — calma, dá sinais de manilha | **Zé Vinicius** (`ze_vinicius`, dramático) & **Natalia** (`natalia`, do gato laranja e vestido estampado) | Moeda de Bronze + [[Itens Coletáveis\|Óculos de Raio-X]] |
| **Mesa 2** (`mesa_2.json`) | **D'Arby Apostador** (`darby`) — lê dedos e aposta até a cerveja | **Lucas** (`lucas`, estilo futevôlei) & **Williana** (`williana`, diagnósticos clínicos de blefe) | Moeda de Prata + [[Itens Coletáveis\|Cachaça da Casa]] |
| **Mesa 3** (`mesa_3.json`) | **Tsuneide** (`tsuneide`) — "nunca perco… quase nunca" | **Seu Madrugada** (`seu_madrugada`, 14 meses de fiado) & **Tirion Lannistrago** (`tirion`, vinho e cartas) | Moeda de Ouro + [[Itens Coletáveis\|Baralho Marcado]] |
| **Desafio Final** (`desafio_final.json`) | **Caio** (`caio`) — vocabulário ágil/sprint & Red Hot Chili Peppers | **Sr. Ovudo Dumpty** (`ovudo`, dono do bar) & **Deadpinga** (`deadpinga`, quebra a 4ª parede) | Dívida de R$ 5.000 rasgada |

### Outros Personagens Narrativos
- **Gartô Baleno** (`garto`, expressões `preocupado` e `determinado`) — protagonista endividado tentando reconciliar o casamento.
- **NPC Bêbado** (sprite `npc_bebado`, sem retrato dedicado) — dá dicas de sinais, blefe e uso de itens no salão do bar.
- **Esposa de Gartô** e **Narrador** (sem retrato dedicado) — aparecem nas cutscenes finais (`desafio_final_vitoria` e `desafio_final_derrota`).

> [!warning] Divergência identificada na branch `main` (`455756c`)
> Em `data/tables.py` (commit `455756c`), os nomes, `player_id`s e falas das mesas ainda usam **personagens placeholder** (*Zé da Mesa, Chico Blefe, Tico Pinga, Dona Lúcia, Seu Valdir, Mané Copas, Garçom Cascudo* e *Parceiro* genérico), enquanto `data/dialogues/*.json` e `assets/portraits/*.png` já trazem o **elenco definitivo** (*Fernanda, Zé Vinicius, Natalia, D'Arby, Lucas, Williana, Tsuneide, Seu Madrugada, Tirion, Caio, Deadpinga*). Por consequência, em [[Mesa de Truco (UI)]], os retratos de pixel art desses personagens ainda não aparecem automaticamente na mesa (exceto `garto` e `ovudo_dumpty`). Registrado em [[Pontos de Atenção e Roadmap]].

---

## 📎 Conexões
- Relacionados: [[Sistema de Diálogos e Roteiros]] · [[IA dos Bots e Sinais]] · [[Motor Paulista 2v2]] · [[Mesa de Truco (UI)]] · [[Pixel Art, Cartas e Pipeline]] · [[Pontos de Atenção e Roadmap]]
