---
title: Cena de Diálogos
aliases:
  - DialogueScene
  - Cutscenes
  - DialogueLayout
tags:
  - scenes
  - dialogos
  - narrativa
source_files:
  - scenes/dialogue.py
branch: main
commit: 455756c
---

# 💬 Cena de Diálogos e Cutscenes (`DialogueScene`)

> [!abstract] Resumo
> `scenes/dialogue.py` implementa `SceneState.CUTSCENE`: carrega roteiros validados via [[Sistema de Diálogos e Roteiros|dialogue_loader]], renderiza a caixa de diálogo com retrato (ou avatar fallback determinístico), quebra/limita linhas de texto dinamicamente e decide a cena de destino ao término ou ao pular.

Parte de [[Máquina de Estados de Cenas]] · Índice: [[00 - Índice (MOC)]].

---

## 🎮 Controles e Fluxo de Entrada

### Contexto Esperado em `on_enter(context)`
```python
{
    'dialogue_id': 'mesa_1',          # obrigatório (str em snake_case)
    'next_state': SceneState.TRUCO,   # opcional (SceneState ou str)
    'next_context': {'table_id': 'mesa_1'},  # opcional (dict)
}
```
Se `dialogue_id` estiver ausente ou não for `str`, levanta `ValueError`. O roteiro é carregado de disco via `load_dialogue(dialogue_id)`.

### Controles do Jogador
- **Avançar fala (`advance()`)**: `Espaço`, `Enter`, `KP_Enter` ou clique esquerdo dentro da caixa de diálogo (`layout.box`, que inclui o botão *Avançar* / *Fim*).
- **Pular diálogo (`skip()`)**: `Esc` ou clique esquerdo no botão *Pular >>* (`layout.skip_button`).

### Ordem de Resolução do Destino (`_finish()`)
Ao concluir a última fala ou ao pular, a cena escolhe o próximo estado nesta ordem estrita de precedência:
1. `next_state` (com `next_context`) recebido via `context` em `on_enter()`;
2. `proxima_cena` declarada no JSON do roteiro (`self._script_state`);
3. `self.manager.go_back(self._next_context)` caso exista `previous_state`.

---

## 📐 Layout e Renderização (`DialogueLayout`)

Calculado dinamicamente por `DialogueLayout.for_size(width, height)` a cada `draw()` (padrão `1280 × 720`):

| Elemento | Dimensões / Posição |
| --- | --- |
| Caixa de diálogo (`box`) | Margem lateral/inferior `40 px`, altura `220 px`, padding interno `20 px`, `border_radius=12` |
| Retrato (`portrait`) | `180 × 180 px` à esquerda dentro da caixa, cantos arredondados via máscara `BLEND_RGBA_MIN` (`radius=8`) |
| Área de texto (`text_area`) | À direita do retrato até a borda direita da caixa; nome do falante no topo, texto quebrado abaixo (`y + 44`) |
| Botão *Avançar* / *Fim* | `140 × 40 px` no canto inferior direito da caixa (muda o rótulo para `'Fim'` na última fala) |
| Botão *Pular >>* | `150 × 44 px` posicionado `12 px` acima do canto superior direito da caixa |
| Progresso e Dica | Indicador `índice/total` à esquerda do botão Avançar; dica `'Clique ou pressione [Espaço/Enter] para continuar'` alinhada à esquerda |

---

## 🛠️ Utilitários Reutilizáveis

O módulo exporta funções puras (também reutilizadas em [[Mesa de Truco (UI)]]):

- `wrap_text(text, font, max_width) -> list[str]` — quebra texto por palavras respeitando `max_width` e preservando quebras de linha explícitas (`splitlines()`).
- `fit_lines(lines, max_lines, font, max_width) -> list[str]` — limita a quantidade de linhas visíveis acima dos botões e aplica reticências (`…`) se houver truncamento.
- `speaker_color(speaker: str) -> ColorRGB` — gera cor determinística em HSV a partir de `zlib.crc32(speaker.encode('utf-8'))` para avatares placeholder.
- `speaker_initials(speaker: str) -> str` — extrai até 2 iniciais ignorando títulos terminados em ponto (ex.: `'Sr. Ovudo Dumpty'` → `'OD'`).

### Resolução de Retratos (`_portrait_for`)
1. Tenta `<retrato>_<expressao>` no [[Tema Visual e Assets|AssetLoader]].
2. Se não houver, tenta `<retrato>`.
3. Se não houver arte nem arquivo (ex.: `"Narrador"`, `"Esposa de Gartô"`, `"NPC Bêbado"`), gera avatar colorido com `speaker_color` + `speaker_initials` + nome da expressão no rodapé do quadrado.
4. Aplica `_round_corners` e armazena em cache local por chave `(speaker, portrait, expression)`.

---

## 📎 Conexões
- Relacionados: [[Sistema de Diálogos e Roteiros]] · [[Mapa do Bar]] · [[Mesa de Truco (UI)]] · [[Tema Visual e Assets]] · [[Máquina de Estados de Cenas]]
