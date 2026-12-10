---
title: Sistema de Diálogos e Roteiros
aliases:
  - dialogue_loader.py
  - Roteiros JSON
  - Narrativa
tags:
  - data
  - dialogos
  - narrativa
  - json
source_files:
  - data/dialogues/dialogue_loader.py
  - data/dialogues/*.json
branch: main
commit: 455756c
---

# 📜 Sistema de Diálogos e Catálogo de Roteiros

> [!abstract] Resumo
> `data/dialogues/dialogue_loader.py` carrega e valida estritamente todos os roteiros JSON em `data/dialogues/*.json` como objetos imutáveis (`DialogueScript` e `DialogueLine`), alimentando [[Cena de Diálogos|DialogueScene]]. Na `main`, existem **15 roteiros completos** cobrindo introdução, dicas, bloqueio do boss, pré-jogo, vitórias e derrotas de todas as 4 mesas.

Parte de [[00 - Índice (MOC)]] · Relacionado a [[Cena de Diálogos]] e [[Catálogo de Mesas e Elenco]].

---

## 📐 Esquema JSON Validado (`dialogue_loader.py`)

```json
{
  "id_cena": "introducao",
  "proxima_cena": "bar_map",
  "falas": [
    {
      "personagem": "Gartô",
      "texto": "Cinco mil? Ovudo, eu não tenho nem pra pagar a saideira de hoje.",
      "retrato": "garto",
      "expressao": "preocupado"
    }
  ]
}
```

### Regras de Validação (`load_dialogue` / `parse_dialogue`)
- `dialogue_id` e `id_cena` devem seguir `^[a-z0-9_]+$` (`snake_case`) e **coincidir exatamente** com o nome do arquivo `<id_cena>.json`.
- `proxima_cena` (opcional, `str | None`; também aceita a chave legada `proxima_acao`): deve corresponder a um valor de `SceneState` (ex.: `'bar_map'`, `'truco'`, `'victory'`, `'defeat'`).
- `falas`: lista obrigatória e não vazia; cada item exige `personagem` e `texto` (strings não vazias após `strip()`) e aceita `retrato` e `expressao` opcionais (`str | None`).
- Qualquer violação levanta `DialogueFormatError(ValueError)` com mensagem indicando arquivo, linha/coluna ou número da fala.
- `list_dialogues(folder=DIALOGUES_DIR)` lista todos os `.json` disponíveis em ordem alfabética.

---

## 📚 Catálogo dos 15 Roteiros na `main`

| `id_cena` | `proxima_cena` | Nº Falas | Personagens | Papel Narrativo |
| --- | --- | --- | --- | --- |
| `introducao` | `bar_map` | 4 | Sr. Ovudo Dumpty, Gartô | Estabelece a dívida de R$ 5.000 e o desafio das 3 mesas + Boss |
| `npc_bebado` | `bar_map` | 5 | NPC Bêbado, Gartô | Tutorial diegético de sinais do parceiro, leitura de blefe e itens |
| `boss_bloqueado` | `bar_map` | 3 | Sr. Ovudo Dumpty, Gartô | Exibido quando Gartô tenta desafiar Ovudo com menos de 3 moedas |
| `mesa_1` | `truco` | 8 | Fernanda, Zé Vinicius, Gartô, Natalia | Abertura da Mesa 1 |
| `mesa_1_vitoria` | `bar_map` | 4 | Zé Vinicius, Fernanda, Gartô | Pós-vitória Mesa 1 (Moeda de Bronze + Óculos de Raio-X) |
| `mesa_1_derrota` | `bar_map` | 4 | Zé Vinicius, Natalia, Fernanda, Gartô | Pós-derrota Mesa 1 |
| `mesa_2` | `truco` | 9 | D'Arby Apostador, Williana, Gartô, Lucas | Abertura da Mesa 2 |
| `mesa_2_vitoria` | `bar_map` | 4 | Lucas, Williana, D'Arby Apostador, Gartô | Pós-vitória Mesa 2 (Moeda de Prata + Cachaça da Casa) |
| `mesa_2_derrota` | `bar_map` | 3 | Williana, Lucas, Gartô | Pós-derrota Mesa 2 |
| `mesa_3` | `truco` | 9 | Tsuneide, Seu Madrugada, Tirion Lannistrago, Gartô | Abertura da Mesa 3 |
| `mesa_3_vitoria` | `bar_map` | 4 | Seu Madrugada, Tirion Lannistrago, Tsuneide, Gartô | Pós-vitória Mesa 3 (Moeda de Ouro + Baralho Marcado) |
| `mesa_3_derrota` | `bar_map` | 3 | Seu Madrugada, Tsuneide, Gartô | Pós-derrota Mesa 3 |
| `desafio_final` | `truco` | 10 | Sr. Ovudo Dumpty, Deadpinga, Gartô, Caio | Abertura da Mesa VIP contra o Boss |
| `desafio_final_vitoria` | `victory` | 6 | Sr. Ovudo Dumpty, Deadpinga, Caio, Gartô, Narrador | Final bom: comanda rasgada, reconciliação honesta |
| `desafio_final_derrota` | `defeat` | 9 | Sr. Ovudo Dumpty, Deadpinga, Caio, Esposa de Gartô, Gartô, Narrador | Final ruim: dívida descoberta, esposa vai embora |

---

## 🕸️ Grafo Narrativo dos Roteiros

```mermaid
flowchart TD
    INTRO["introducao"] --> MAP["bar_map"]
    MAP --> NPC["npc_bebado"] --> MAP
    MAP --> LOCK["boss_bloqueado"] --> MAP

    MAP --> M1["mesa_1"] --> T1["truco (Mesa 1)"]
    T1 -.-> M1V["mesa_1_vitoria"] --> MAP
    T1 -.-> M1D["mesa_1_derrota"] --> MAP

    MAP --> M2["mesa_2"] --> T2["truco (Mesa 2)"]
    T2 -.-> M2V["mesa_2_vitoria"] --> MAP
    T2 -.-> M2D["mesa_2_derrota"] --> MAP

    MAP --> M3["mesa_3"] --> T3["truco (Mesa 3)"]
    T3 -.-> M3V["mesa_3_vitoria"] --> MAP
    T3 -.-> M3D["mesa_3_derrota"] --> MAP

    MAP -->|3 moedas| DF["desafio_final"] --> T4["truco (Boss)"]
    T4 -.-> DFV["desafio_final_vitoria"] --> VIC["victory"]
    T4 -.-> DFD["desafio_final_derrota"] --> DEF["defeat"]
```

> [!note] Roteiros de pós-partida
> Os 8 arquivos `*_vitoria.json` e `*_derrota.json` já estão escritos, validados e com `proxima_cena` configurada (`bar_map`, `victory` ou `defeat`), aguardando apenas o encerramento automático de partida em [[Mesa de Truco (UI)]] para serem disparados ao final de cada jogo (ver [[Pontos de Atenção e Roadmap]]).

---

## 📎 Conexões
- Relacionados: [[Cena de Diálogos]] · [[Catálogo de Mesas e Elenco]] · [[Mapa do Bar]] · [[Menu Principal e Telas Finais]]
