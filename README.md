# 🃏 O Bar do Truco

Jogo 2D desenvolvido em **Python** com **pygame-ce**, estruturado com base nos princípios de **Orientação a Objetos**, para o projeto da disciplina de **Introdução à Programação (CIN0133)**, turma de **Sistemas de Informação**, 2026.2.

Este README é também o **relatório do projeto**. Cada item exigido nas diretrizes da disciplina tem uma seção própria:

| Item das diretrizes | Seção |
|---------------------|-------|
| Título do projeto e membros da equipe | [👥 Equipe](#-equipe) |
| Instruções de como o projeto deve ser rodado | [🕹️ Instruções para executar](#️-instruções-para-executar) |
| Capturas de tela do sistema funcionando | [🖼️ Galeria](#️-galeria) |
| Requisitos mínimos (2D, objeto controlado, 3 coletáveis, contador por tipo, OO) | [✅ Requisitos mínimos](#-requisitos-mínimos) |
| Arquitetura e organização do código | [🏗️ Arquitetura](#️-arquitetura) |
| Ferramentas, bibliotecas e frameworks, com justificativas | [🛠️ Ferramentas e justificativas](#️-ferramentas-e-justificativas) |
| Divisão de trabalho (quem fez o quê) | [🤝 Divisão de trabalho](#-divisão-de-trabalho) |
| Conceitos da disciplina utilizados e onde | [📚 Conceitos da disciplina](#-conceitos-da-disciplina) |
| Desafios, erros e lições aprendidas | [🧗 Desafios, erros e lições](#-desafios-erros-e-lições) |

---

## 👥 Equipe

| Nome | Login | GitHub |
|------|-------|--------|
| Caio Manoel Tenório de Araújo | cmta | [@caiomta](https://github.com/caiomta) |
| José Vinícius Albino | jva2 | [@jva2-cyber](https://github.com/jva2-cyber) |
| Lucas de Oliveira Bernardino | lob | [@0guruzet](https://github.com/0guruzet) |
| Maria Fernanda Soares dos Santos | mfss | [@mfss95](https://github.com/mfss95) |
| Natália Santos Bourbon de Oliveira | nsbo | [@nataliabourbon](https://github.com/nataliabourbon) |
| Williana Beatriz Gomes dos Santos | wbgs | [@willianabeatriz](https://github.com/willianabeatriz) |

---

## 🕹️ Instruções para executar

**Requisitos:** Python 3.12 com o módulo `venv` instalado.

> Escolhemos o módulo `venv`, que faz parte do próprio Python, para criar um **ambiente virtual** do projeto: uma pasta `.venv` com um Python só para o jogo, onde ficam instalados apenas os pacotes do `requirements.txt`. Assim todo mundo do grupo roda o jogo com as mesmas versões (`pygame-ce 2.5.8` e `ruff 0.17.6`), sem bagunçar o que já está instalado no computador e sem o famoso "na minha máquina funciona". Preferimos o `venv` a ferramentas como Conda ou Poetry por ser o caminho mais simples: não depende de nenhuma ferramenta de fora do Python. No Windows e no macOS ele já vem instalado; no Linux (Ubuntu / Mint) basta instalar um pacote, como mostrado abaixo.

- **Linux (Ubuntu / Mint):** o `venv` vem em um pacote separado. Instale com:

  ```bash
  $ sudo apt install python3.12-venv
  ```

- **Windows:** instale o Python 3.12 pelo site [python.org](https://www.python.org/downloads/) (o `venv` já vem incluído) e marque a opção **"Add python.exe to PATH"**.

Para conferir a versão: `python3.12 --version` (Linux / macOS) ou `py -3.12 --version` (Windows).

1. Clone o projeto

```bash
$ git clone https://github.com/caiomta/o-bar-do-truco.git
```

2. Entre na pasta e crie o ambiente virtual (venv) com o Python 3.12

```bash
$ cd o-bar-do-truco

# Linux / macOS
$ python3.12 -m venv .venv

# Windows (PowerShell)
> py -3.12 -m venv .venv
```

3. Ative o ambiente virtual

```bash
# Linux / macOS
$ source .venv/bin/activate

# Windows (PowerShell)
> .venv\Scripts\Activate.ps1
```

Com o ambiente ativo, aparece `(.venv)` no início da linha do terminal. Ative-o sempre que abrir um terminal novo para rodar o jogo.

4. Instale as dependências

```bash
$ pip install -r requirements.txt
```

5. Execute o arquivo principal

```bash
$ python main.py
```

---

## 🖼️ Galeria

| | |
|---|---|
| ![Menu inicial](docs/screenshots/01_menu.png) **Menu inicial** | ![Como Jogar](docs/screenshots/02_como_jogar.png) **Controles / Como Jogar** |
| ![Diálogo](docs/screenshots/03_dialogo.png) **Cutscene de introdução** | ![Mapa do bar](docs/screenshots/04_bar.png) **Mapa do bar**: HUD com moedas (2/3) e contador por tipo de coletável |
| ![Mesa de truco](docs/screenshots/05_truco.png) **Mesa de truco 2v2**: sinal ao parceiro, falas e tiques dos bots | ![Inventário](docs/screenshots/06_inventario_boss.png) **Inventário** na mesa do Boss, com os 3 coletáveis |
| ![Vitória](docs/screenshots/07_vitoria.png) **Tela de vitória** | |

---

## 📖 A história

Depois de 15 anos de casamento, a esposa de **Gartô Baleno** pediu a separação. Arrasado, ele foi afogar as mágoas no **Bar do Truco**, e em apenas um mês acumulou uma dívida de **R$ 5.000** entre bebidas de procedência altamente duvidosa, apostas e outras péssimas decisões.

Até que o telefone tocou: era a ex-esposa, querendo reconciliar. Só que agora Gartô está lascado. Como contar sobre a dívida sem perder de vez a chance de reatar?

Em desespero, Gartô desabafou com quem estivesse por perto, e a história chegou aos ouvidos do dono do bar, **Sr. Ovudo Dumpty**, um ovo muito malandro que não resiste a um bom desafio. A proposta foi simples:

> **Vença as 3 mesas, cada uma com adversários inusitados, e depois enfrente o próprio Ovudo Dumpty no desafio final. Se ganhar, a dívida será perdoada.**

Ajude Gartô a limpar o nome e voltar para os braços da amada!

---

## 🎮 Como funciona

O jogo alterna duas partes:

1. **Exploração do bar:** o jogador controla Gartô pelo salão, conversa com o NPC Bêbado e escolhe uma mesa.
2. **Partidas de truco:** cada mesa é uma partida de **Truco Paulista 2v2** até 12 pontos, com vira e manilha, pedidos de truco/seis/nove/doze, mão de 11 e mão de ferro. Gartô joga em dupla com um parceiro controlado pelo computador, contra dois adversários com personalidades diferentes.

Cada mesa vencida dá **1 moeda** e **1 item especial**. Com as **3 moedas**, o cordão da sala VIP sai do caminho e Gartô pode desafiar o Sr. Ovudo Dumpty. Vencer o Boss leva ao final feliz; perder qualquer partida leva ao final da derrota. Das telas finais é possível **Jogar Novamente**.

O documento de design completo (GDD) está em [docs/ideia.md](docs/ideia.md).

### 🪑 As mesas

| Fase | Parceiro de Gartô | Adversários | Recompensa |
|------|-------------------|-------------|------------|
| Mesa 1 | Fernanda | Zé Vinicius e Natalia | 🥉 moeda de bronze e Óculos de Raio-X |
| Mesa 2 | D'Arby Apostador | Williana e Lucas | 🥈 moeda de prata e Cachaça da Casa |
| Mesa 3 | Tsuneide | Seu Madrugada e Tirion Lannistrago | 🥇 moeda de ouro e Baralho Marcado |
| **Desafio final** | Caio | **Sr. Ovudo Dumpty** e Deadpinga | O perdão da dívida de R$ 5.000 |

Os adversários têm **arquétipos** (agressivo, calculista, caótico e chefe) e um **nível de bebedeira** que afeta o blefe. Os dois aparecem numa etiqueta acima do retrato, junto com balões de fala e "tiques" que denunciam blefes.

### 🍺 Coletáveis

| Item | Mesa de origem | Efeito na mesa do Boss |
|------|----------------|------------------------|
| 🕶️ Óculos de Raio-X | Mesa 1 | Revela uma carta da mão de um adversário na rodada atual. |
| 🥃 Cachaça da Casa | Mesa 2 | Anula um pedido de aumento de truco feito pelos adversários. |
| 🃏 Baralho Marcado | Mesa 3 | Troca a carta vira da rodada atual, mudando a manilha. |

O HUD do bar mostra as **moedas (0/3)** e a **quantidade coletada de cada tipo de item**. O inventário (tecla `I`) mostra os mesmos contadores e, na mesa do Boss, permite usar os itens.

---

## ⌨️ Controles

### No menu e nas telas finais

| Ação | Teclado | Mouse |
|------|---------|-------|
| Escolher a opção | `↑` `↓` | Passar o mouse sobre a opção |
| Confirmar | `Enter` | Clique na opção |
| Voltar de **Controles / Como Jogar** | `Esc` | Botão **Voltar** |

### No bar

| Ação | Teclado | Mouse |
|------|---------|-------|
| Andar | `W` `A` `S` `D` ou setas | Clique no destino |
| Interagir (mesa, NPC, Ovudo) | `E` ou `Enter` | Clique no objeto |
| Abrir/fechar o inventário | `I` (`Esc` também fecha) | Botão **[I] Inventário** |

### Nos diálogos

| Ação | Teclado | Mouse |
|------|---------|-------|
| Avançar a fala | `Espaço` ou `Enter` | Clique na caixa ou no botão **Avançar** |
| Pular o diálogo | `Esc` | Botão **Pular >>** |

### Na mesa de truco

| Ação | Teclado | Mouse |
|------|---------|-------|
| Jogar uma carta | `1` `2` `3`, ou `←` `→` + `Enter`/`Espaço` | Clique na carta |
| Pedir truco / seis / nove / doze | `T` | Botão na lateral direita |
| Responder a um pedido | `A` aceitar, `S` subir, `C` correr | Botões na lateral direita |
| Mão de 11 | `A` ou `Enter` jogar, `C` correr | Botões na lateral direita |
| Sinal ao parceiro | `F1` a `F4` | Painel **Sinais ao parceiro** |
| Inventário (usar itens no Boss) | `I` | Botão **[I] Inventário** |
| Fim da partida | `Enter` | Botão **Voltar ao bar** / **Continuar** |

### Áudio

| Ação | Teclado |
|------|---------|
| Ligar/desligar o som (em qualquer tela) | `M` |

O jogo tem trilhas para o menu, o bar e o desafio final, além de efeitos sonoros para cartas, truco, sinais, moedas, coleta de itens, vitória e derrota.

---

## ✅ Requisitos mínimos

| Requisito das diretrizes | Como o jogo atende | Onde está no código |
|--------------------------|--------------------|---------------------|
| Sistema interativo em **ambiente 2D** | Salão do bar em grade de tiles 64x64, com paredes, balcão, mesas, NPC e sala VIP | `scenes/bar_map.py` (`BarMapScene`) |
| O usuário **controla um objeto** | Gartô anda pelo teclado (WASD/setas) ou pelo mouse (clique no destino), com colisão | `scenes/bar_map.py` (`Player`) |
| No mínimo **três tipos distintos de objetos coletáveis** | Óculos de Raio-X, Cachaça da Casa e Baralho Marcado (além das moedas de bronze, prata e ouro) | `data/items.py` (`Item`, `ITEMS`) |
| **Registro da quantidade coletada de cada tipo** | `GameState` e `Inventory` guardam as moedas e os itens por tipo | `core/game_state.py`, `core/inventory.py` |
| **Exibição** dessas quantidades ao usuário | HUD no topo do bar ("Moedas: 2/3", "Óculos: 1/1 \| Cachaça: 1/1 \| Baralho: 0/1") e overlay do inventário | `scenes/bar_map.py`, `ui/inventory_overlay.py` |
| Estruturado com **Orientação a Objetos** | Cenas, sprites, motor de truco, bots, itens e estado são classes | [🏗️ Arquitetura](#️-arquitetura) |
| Desenvolvido exclusivamente em **Python** | Todo o código é Python; os únicos pacotes externos são `pygame-ce` e `ruff` | `requirements.txt` |

---

## 🏗️ Arquitetura

O código é dividido em camadas: **`core/`** guarda as regras e o estado do jogo, sem desenhar nada; **`scenes/`** tem as telas; **`ui/`** cuida da aparência; **`data/`** guarda o conteúdo (mesas, itens, roteiros). O `main.py` cria o `SceneManager`, registra as cenas e roda o loop do PyGame. A cada quadro, o gerenciador repassa eventos, atualização e desenho para a cena ativa.

```
o-bar-do-truco/
├── main.py                 # ponto de entrada: cria o SceneManager e roda o loop do jogo
├── core/                   # regras e estado, sem desenho na tela
│   ├── settings.py         # constantes (tela 1280x720, FPS, tamanho dos tiles)
│   ├── game_state.py       # GameState: moedas, mesas vencidas, itens, Boss liberado/derrotado
│   ├── inventory.py        # Inventory: guarda e usa os itens especiais
│   ├── audio.py            # AudioManager: trilhas, efeitos sonoros e mute
│   ├── audio_config.py     # arquivos e volumes de áudio
│   └── truco/              # motor do Truco Paulista 2v2
│       ├── cards.py        # Card, naipes e valores
│       ├── deck.py         # PaulistaDeck: baralho de 40 cartas, vira e manilha
│       ├── betting.py      # BetManager: truco, seis, nove e doze
│       ├── rules.py        # comparação de cartas e vazas
│       ├── states.py       # estados imutáveis da partida (MatchState, RoundState...)
│       ├── engine.py       # TrucoEngine: contrato do motor
│       ├── paulista_engine.py  # PaulistaTrucoEngine: implementação das regras
│       ├── bots.py         # BotState, BotDecision, sinais e contrato BotPolicy
│       └── bot_policy.py   # TrucoBotPolicy: decisões do parceiro, dos rivais e do Boss
├── scenes/                 # telas do jogo
│   ├── manager.py          # SceneManager, SceneState e a classe base Scene
│   ├── main_menu.py        # OptionsScene e MainMenuScene: menu inicial e Como Jogar
│   ├── bar_map.py          # BarMapScene, Player, Obstacle, Interactable: exploração do bar
│   ├── dialogue.py         # DialogueScene: caixas de diálogo com retrato
│   ├── truco_match.py      # TrucoScene: mesa de truco 2v2
│   └── end_screen.py       # EndScreenScene: telas de vitória e derrota
├── ui/                     # aparência
│   ├── theme.py            # paleta de cores
│   ├── assets_loader.py    # AssetLoader: cartas, sprites, retratos e ícones
│   ├── card_art.py         # desenho das cartas
│   ├── pixel_art.py        # desenhos em pixel art gerados por código
│   ├── inventory_overlay.py  # InventoryOverlay: janela do inventário
│   ├── truco_signals.py    # TrucoSignals: painel de sinais e balões dos bots
│   └── mute_indicator.py   # MuteIndicator: aviso de som desligado
├── data/                   # conteúdo do jogo
│   ├── tables.py           # TableConfig: mesas, parceiros e adversários
│   ├── items.py            # Item: catálogo dos itens especiais
│   └── dialogues/          # roteiros em JSON e o carregador (DialogueScript)
├── tools/gerar_arte.py     # gera os PNGs de assets/ a partir do pixel_art.py
├── assets/                 # imagens (cartas, sprites, retratos, itens) e áudio
└── docs/                   # GDD (ideia.md) e capturas de tela
```

### Fluxo entre as cenas

```
Menu ──Jogar──▶ Introdução ──▶ Bar ──mesa──▶ Diálogo ──▶ Truco ──vitória──▶ Bar (+1 moeda e item)
                                │                          └──derrota──▶ Diálogo ──▶ Derrota
                                └──3/3 moedas: Boss──▶ Diálogo ──▶ Truco ──vitória──▶ Diálogo ──▶ Vitória
                                                                          └──derrota──▶ Diálogo ──▶ Derrota
Vitória / Derrota ──Jogar Novamente──▶ Introdução (progresso zerado)
```

### Classes principais

| Classe | Arquivo | Responsabilidade |
|--------|---------|------------------|
| `SceneManager` | `scenes/manager.py` | Troca as cenas e repassa eventos, atualização e desenho para a cena ativa. |
| `Scene` | `scenes/manager.py` | Classe base abstrata: toda cena implementa `on_enter`, `on_exit`, `handle_events`, `update` e `draw`. |
| `BarMapScene` | `scenes/bar_map.py` | Salão do bar, colisões, HUD de moedas e itens, sala VIP e interação com mesas. |
| `Player`, `Obstacle`, `Interactable` | `scenes/bar_map.py` | Sprites do bar: Gartô, paredes e balcão, mesas/NPC/Boss/cordão VIP. |
| `OptionsScene` | `scenes/main_menu.py` | Base das telas com título, texto e opções navegáveis por teclado e mouse. |
| `MainMenuScene` | `scenes/main_menu.py` | Menu inicial: Jogar, Controles / Como Jogar e Sair. |
| `EndScreenScene` | `scenes/end_screen.py` | Telas de vitória e derrota, com Jogar Novamente e Voltar ao Menu Inicial. |
| `DialogueScene` | `scenes/dialogue.py` | Mostra as falas com retrato e segue para a próxima cena. |
| `TrucoScene` | `scenes/truco_match.py` | Mesa 2v2: cartas, vira, placar, apostas, turnos dos bots e fim de partida. |
| `GameState` | `core/game_state.py` | Progresso da campanha: moedas, mesas vencidas, itens, Boss liberado e derrotado. |
| `Inventory` | `core/inventory.py` | Guarda os itens especiais (até 3) e aplica os efeitos no motor. |
| `AudioManager` | `core/audio.py` | Toca trilhas e efeitos sonoros e controla o mute. |
| `TrucoEngine` | `core/truco/engine.py` | Contrato (interface) do motor de truco usado pela cena. |
| `PaulistaTrucoEngine` | `core/truco/paulista_engine.py` | Regras do Truco Paulista 2v2: vazas, pontos, apostas, mão de 11, mão de ferro e sinais. |
| `Card`, `PaulistaDeck` | `core/truco/cards.py`, `core/truco/deck.py` | Cartas, baralho de 40 cartas, vira e manilha. |
| `BetManager` | `core/truco/betting.py` | Pedidos de truco, seis, nove e doze. |
| `TrucoBotPolicy` | `core/truco/bot_policy.py` | Decisões dos bots conforme arquétipo, bebedeira, blefe e sinais do parceiro. |
| `TableConfig` | `data/tables.py` | Configuração de cada mesa: jogadores, arquétipos, falas e recompensa. |
| `Item` | `data/items.py` | Item especial: nome, descrição, mesa de origem e tipo de efeito. |
| `DialogueScript` | `data/dialogues/dialogue_loader.py` | Lê e valida os roteiros em JSON. |
| `AssetLoader` | `ui/assets_loader.py` | Carrega as imagens e desenha uma versão por código quando falta o PNG. |
| `InventoryOverlay` | `ui/inventory_overlay.py` | Janela do inventário com contadores por tipo e uso de itens. |
| `TrucoSignals` | `ui/truco_signals.py` | Painel de sinais ao parceiro, etiquetas e balões dos bots. |

---

## 🛠️ Ferramentas e justificativas

### Linguagem e bibliotecas

| Biblioteca | Para que foi usada | Por que foi escolhida |
|------------|--------------------|-----------------------|
| **Python 3.12** | Todo o código do jogo. | Linguagem exigida pela disciplina. |
| **pygame-ce 2.5** | Janela, loop de eventos, teclado e mouse, sprites com colisão, desenho de imagens e texto, e áudio (`pygame.mixer`). | É voltada para jogos 2D e é a biblioteca usada na disciplina. Escolhemos a edição da comunidade (*Community Edition*) porque tem a mesma API do PyGame, é mais atualizada e funciona nas versões recentes do Python. |
| **Ruff** | Verificar e formatar o código (`ruff check` e `ruff format`). | Com seis pessoas escrevendo código, garante um estilo único e aponta erros antes do merge. Roda automaticamente em cada pull request. |
| `json` *(biblioteca padrão)* | Ler os roteiros de diálogo em `data/dialogues/`. | Os textos ficam em arquivos separados, que podem ser escritos e corrigidos sem mexer no código. |
| `random` *(biblioteca padrão)* | Embaralhar o baralho e sortear as decisões e falas dos bots. | Sem aleatoriedade, todas as partidas seriam iguais. |
| `dataclasses` e `enum` *(biblioteca padrão)* | Modelar itens, mesas, cartas e estados da partida. | Criam classes de dados e conjuntos de opções fixas com pouco código e menos chance de erro. |
| `abc` e `typing` *(biblioteca padrão)* | Classe abstrata `Scene` e contratos `TrucoEngine` e `BotPolicy`. | Definem o que cada parte do código precisa oferecer, para que cada integrante pudesse trabalhar na sua parte sem depender da dos outros estar pronta. |
| `pathlib` *(biblioteca padrão)* | Montar os caminhos de imagens, sons e roteiros. | Os caminhos funcionam igual no Linux, no macOS e no Windows. |

### Ambiente e organização

| Ferramenta | O que é | Por que foi usada |
|------------|---------|-------------------|
| **venv** | Módulo da biblioteca padrão do Python que cria um ambiente virtual: uma pasta (`.venv`) com um Python isolado e só os pacotes do projeto, instalados a partir do `requirements.txt`. | Faz parte do Python, sem depender de outra ferramenta (como Conda ou Poetry). Todos rodam o jogo com as mesmas versões de pacotes (`pygame-ce 2.5.8` e `ruff 0.17.6`), sem conflito com o que já está instalado no computador. Evita o "na minha máquina funciona". |
| **Git e GitHub** | Controle de versão e hospedagem do código. | Uso obrigatório na disciplina. Cada tarefa foi feita numa branch própria e entrou na `main` por pull request revisado, com checagem automática do Ruff. |
| **GitHub Projects (Kanban)** | Quadro de tarefas ligado às issues do repositório. | Cada tarefa tem responsável, prioridade e tamanho, nas colunas A fazer → Em progresso → Em revisão → Aprovado. Assim todos sabiam o que estava com quem. |

### Direção de arte: pixel art

Os sprites do bar, os retratos dos personagens, as cartas, as moedas e os itens são em **pixel art**, desenhados por código em `ui/pixel_art.py` e exportados para PNG em `assets/` por `tools/gerar_arte.py`. Escolhemos esse caminho porque:

- **Combina com o jogo:** um jogo 2D em grade de tiles, com clima de boteco e humor, pede um visual retrô e simples.
- **É viável para o grupo:** não precisa de artista nem de programa de desenho; qualquer integrante consegue ajustar a arte editando código Python.
- **Mantém o estilo único:** todas as imagens são grades de pixels com a mesma paleta de cores (`PALETTE`), então o jogo inteiro fica coerente.
- **Evita problemas de direitos autorais:** toda a arte é original, sem imagens tiradas da internet.
- **Fica versionada como código:** cada mudança na arte aparece no Git e passa por revisão, como o resto do projeto. Se faltar algum PNG, o `AssetLoader` desenha a versão por código, e o jogo continua funcionando.

---

## 🤝 Divisão de trabalho

O trabalho foi dividido em issues no Kanban do GitHub Projects, cada uma com um responsável. Abaixo, as principais entregas de cada integrante (com os pull requests mergeados).

| Integrante | Principais contribuições |
|------------|--------------------------|
| **Caio** | Coordenação do Kanban e revisão das PRs; estrutura inicial do projeto (#31); `SceneManager` e contrato das cenas (#35); contratos do motor de truco (#36) e dos coletáveis/inventário (#37); consolidação da estrutura base (#62); IA cooperativa do parceiro e sistema de sinais no motor (#78); elenco final das mesas (#83); efeitos sonoros da mesa de truco (#89). |
| **José Vinícius** | Roteiros de cutscenes e diálogos (issue #26, junto com Maria Fernanda); propostas de menu e telas finais (PR #66), de áudio (PR #71) e de sinais (PR #85). |
| **Lucas** | Cartas, baralho, apostas e motor do Truco Paulista 2v2 (#33); overlay do inventário (#68); efeitos dos itens no motor (#76); arquétipos, tiques e IA dos bots e do Boss (#77); catálogo final e regras dos itens (#86). |
| **Maria Fernanda** | História e README; diálogos: esquema JSON, carregador e `DialogueScene` (#49, #50, #69), roteiros das mesas (#59); direção de arte em pixel art e `AssetLoader` (#57, #82); layout da mesa 2v2 (#70); sistema de áudio (#73); menu inicial, telas finais e Como Jogar (#74, #87); sala VIP e desfechos da batalha final (#84); integração dos sinais na mesa (#65, com Williana); documentação (#61, #72). |
| **Natália** | Protótipo e mapa jogável do bar com colisões (#34, #39); progressão por moedas e controles híbridos teclado/mouse (#48); estado global, fluxo de derrota e reinício da campanha (#88). |
| **Williana** | Controles de jogada e ciclo de turnos da mesa (#67); interface de sinais ao parceiro e reações dos bots (#65). |

---

## 📚 Conceitos da disciplina

| Conceito | Onde foi usado |
|----------|----------------|
| **Comandos condicionais** | Regras do truco (quem vence a vaza, mão de 11, mão de ferro) em `core/truco/rules.py` e `core/truco/paulista_engine.py`; desbloqueio do Boss com 3 moedas em `BarMapScene` (`scenes/bar_map.py`). |
| **Laços de repetição** | Loop principal do jogo (`while running`) em `main.py`; montagem do mapa percorrendo a grade `BAR_LAYOUT` em `BarMapScene._build_map`; desenho dos quatro jogadores em `TrucoScene.draw`. |
| **Strings e f-strings** | Textos do HUD, como `f'Moedas: {self.game_state.coins}/{REQUIRED_BOSS_COINS}'` em `BarMapScene`. |
| **Listas e tuplas** | `BAR_LAYOUT` (lista de strings com o mapa) em `scenes/bar_map.py`; `ITEMS` (tupla com os três coletáveis) em `data/items.py`; os jogadores da mesa (tupla) em `build_table_players` (`data/tables.py`). |
| **Funções** | Funções como `get_table_config` e `build_table_players` (`data/tables.py`) e `get_manilha_rank` e `resolve_trick_winner` (`core/truco/rules.py`), com parâmetros e retorno. |
| **Escopo de variáveis** | Em `scenes/bar_map.py`: `BAR_LAYOUT` é uma constante **global** do módulo, lida dentro dos métodos; em `_build_map`, `rope_tiles` é uma variável **local**, que só existe durante a montagem do mapa; o resultado vai para o **atributo** `self.vip_rope`, que vive enquanto a cena existir. |
| **Dicionários** | `TABLE_CONFIGS` (mesa → configuração) em `data/tables.py`; `INTERACTION_LABELS` (objeto → nome na tela) em `scenes/bar_map.py`; itens do inventário em `dict[str, Item]` em `core/inventory.py`. |
| **Classes e objetos** | Cenas, sprites, motor de truco, bots, inventário e estado do jogo são classes (ver [Arquitetura](#️-arquitetura)). Um único `GameState` é criado em `main.py` e compartilhado entre as cenas. |
| **Encapsulamento** | `Inventory` guarda os itens em atributos privados (`_items`, `_max_capacity`) e só permite alterá-los por métodos e `@property`; `GameState` só muda o progresso por métodos como `record_table_victory` e `record_defeat`. |
| **Herança** | `Scene` → `BarMapScene`, `DialogueScene`, `TrucoScene` e `OptionsScene`; `OptionsScene` → `MainMenuScene` e `EndScreenScene`; `pygame.sprite.Sprite` → `Obstacle` → `Interactable`. As subclasses reaproveitam o código da classe mãe com `super()`. |
| **Polimorfismo** | O `SceneManager` chama `handle_events`, `update` e `draw` da cena ativa sem saber qual é: cada cena responde do seu jeito. A `TrucoScene` funciona com qualquer motor que siga o contrato `TrucoEngine` e qualquer bot que siga `BotPolicy`. |
| **Abstração** | `Scene` é uma classe abstrata (`ABC` com `@abstractmethod`) em `scenes/manager.py`: define o que toda cena precisa ter, sem implementar. Os contratos `TrucoEngine`, `BotPolicy` e `Deck` usam `typing.Protocol` com a mesma ideia. |
| **Pygame e GitHub** | Todo o jogo usa pygame-ce (janela, eventos, sprites, colisão, imagens, texto e som); o desenvolvimento foi feito no GitHub, com uma branch por tarefa e pull requests revisados (ver [Ferramentas](#️-ferramentas-e-justificativas)). |
| **Leitura de arquivos** | Roteiros `.json` lidos com `open` e `json.load` em `data/dialogues/dialogue_loader.py`; imagens e sons carregados de `assets/`. |
| **Tratamento de exceções** | `try`/`except` ao iniciar o áudio (`core/audio.py`), para o jogo rodar mesmo sem placa de som; `raise ValueError`/`TypeError` nas validações de `GameState` e `Inventory`; exceção própria `DialogueFormatError` para roteiros inválidos. |
| **Módulos e pacotes** | Código dividido nos pacotes `core`, `scenes`, `ui` e `data`, importados entre si. |
| **Enumerações e dataclasses** | `SceneState`, `MatchPhase`, `PartnerSignal` e `EffectType` como `Enum`; `Item`, `Card`, `BotState` e `MatchState` como `@dataclass`. |
| **Anotações de tipo** | Parâmetros e retornos tipados em todo o código (por exemplo, `def get_table_config(table_id: str) -> TableConfig`). |

---

## 🧗 Desafios, erros e lições

### Qual foi o maior erro cometido durante o projeto? Como vocês lidaram com ele?

Trabalho duplicado. Algumas tarefas foram implementadas duas vezes, em paralelo, por pessoas diferentes: o menu e as telas finais (PRs #66 e #74), o áudio (#71 e #73) e os sinais ao parceiro (#65 e #85). Algumas dessas PRs também foram abertas por upload de arquivos no site do GitHub, e não por clone e commit, o que colocou arquivos nas pastas erradas e sobrescreveu código que já estava na `main`.

Para lidar com isso, passamos a usar o Kanban com **um responsável por issue**, combinamos que cada tarefa continua na mesma PR em vez de abrir uma nova, e escolhemos em cada caso a versão mais fácil de terminar, aproveitando o que a outra tinha de bom.

### Qual foi o maior desafio enfrentado durante o projeto? Como vocês lidaram com ele?

Integrar o trabalho de seis pessoas mexendo ao mesmo tempo nos mesmos arquivos, principalmente a mesa de truco (`scenes/truco_match.py`) e o mapa do bar (`scenes/bar_map.py`). Cada merge na `main` podia gerar conflitos nas PRs que ainda estavam abertas.

Para lidar com isso, definimos **contratos** logo no começo: a classe base `Scene`, o `TrucoEngine` e o `BotPolicy` com `Protocol`, e mocks do motor (#36). Assim cada um pôde trabalhar na sua parte antes de as outras ficarem prontas. Também passamos a atualizar as branches com a `main` com frequência, usamos o Ruff para padronizar o código e fizemos revisão em todas as PRs antes do merge.

### Quais as lições aprendidas durante o projeto?

- **Prazos importam, porque as tarefas dependem umas das outras.** Várias atividades só podiam começar quando outras terminassem: a mesa de truco esperava o motor, os sinais esperavam a IA dos bots, a batalha final esperava o mapa e os itens, e a documentação esperava tudo. Como a equipe não foi muito rígida com os prazos internos, os atrasos se acumularam e muita coisa ficou para a reta final, feita às pressas. Aprendemos que é melhor combinar datas para cada tarefa, priorizar as que bloqueiam outras e avisar cedo quando algo vai atrasar.
- Definir as interfaces entre as partes antes de implementar permite trabalhar em paralelo sem travar os colegas.
- PRs pequenas, com uma tarefa cada, são mais fáceis de revisar e geram menos conflitos.
- Atualizar a branch com a `main` com frequência evita conflitos grandes no final.
- Combinar quem faz cada tarefa, e registrar isso no Kanban, evita retrabalho.
- Revisão de código e uma ferramenta de estilo (Ruff) mantêm o projeto consistente mesmo com muitas mãos.
- Começar pelos requisitos mínimos e só depois incrementar, como as diretrizes recomendam, garantiu um jogo funcional desde cedo.
