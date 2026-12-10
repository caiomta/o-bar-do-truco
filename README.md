# 🃏 O Bar do Truco

> 🚧 **Projeto em desenvolvimento**

Jogo 2D desenvolvido em **Python** com **PyGame**, estruturado com base nos princípios de **Orientação a Objetos**.

---

## 🕹️ Instruções para executar

**Requisitos:** Python 3.12 com o módulo `venv` instalado.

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

## 📖 A história

Depois de 15 anos de casamento, a esposa de **Gartô Baleno** pediu a separação. Arrasado, ele foi afogar as mágoas no **Bar do Truco**, e em apenas um mês acumulou uma dívida de **R$ 5.000** entre bebidas de procedência altamente duvidosa, apostas e outras péssimas decisões.

Até que o telefone tocou: era a ex-esposa, querendo reconciliar. Só que agora Gartô está lascado. Como contar sobre a dívida sem perder de vez a chance de reatar?

Em desespero, Gartô desabafou com quem estivesse por perto, e a história chegou aos ouvidos do dono do bar, **Sr. Ovudo Dumpty**, um ovo muito malandro que não resiste a um bom desafio. A proposta foi simples:

> **Vença as 3 mesas, cada uma com adversários inusitados, e depois enfrente o próprio Ovudo Dumpty no desafio final. Se ganhar, a dívida será perdoada.**

Ajude Gartô a limpar o nome e voltar para os braços da amada!

---

## 🎮 Como funciona

O jogo é dividido em duas partes que se alternam:

1. **Exploração do bar:** o jogador controla Gartô pelo salão do bar, conversa com os frequentadores e escolhe uma mesa.
2. **Partidas de truco:** os níveis do jogo são as mesas de truco. Ao chegar em uma mesa, Gartô forma dupla com um parceiro e enfrenta os dois adversários daquela mesa no **Truco Paulista 2v2**. Os itens coletados dão vantagens durante a partida.

Cada mesa vencida dá **1 moeda** e **1 item**. Com as **3 moedas**, Gartô chega ao **desafio final** contra o dono do bar.

O documento de design completo (GDD) está em [docs/ideia.md](docs/ideia.md).

### 🪑 As mesas

| Fase | Adversários | Recompensa |
|------|-------------|------------|
| Mesa 1 | Zé da Mesa e Chico Blefe | 1 moeda e Óculos de Raio-X |
| Mesa 2 | Tico Pinga e Dona Lúcia | 1 moeda e Cachaça da Casa |
| Mesa 3 | Seu Valdir e Mané Copas | 1 moeda e Baralho Marcado |
| **Desafio final** | **Sr. Ovudo Dumpty** e Garçom Cascudo | O perdão da dívida de R$ 5.000 |

> ⏳ **Nomes provisórios.** O elenco final da cultura pop e o parceiro exclusivo de cada mesa são a **#24** (@jva2-cyber). Há uma proposta de elenco nos diálogos da **PR #59**, aguardando aprovação.

### 🍺 Coletáveis

| Item | Mesa de origem | Efeito |
|------|----------------|--------|
| 🕶️ Óculos de Raio-X | Mesa 1 | Revela uma carta da mão de um adversário na rodada atual. |
| 🥃 Cachaça da Casa | Mesa 2 | Anula um pedido de aumento de truco feito pelos adversários. |
| 🃏 Baralho Marcado | Mesa 3 | Troca a vira da rodada atual, mudando a manilha. |

O contador de moedas e de itens por tipo aparece no topo da tela do bar.

> ⏳ Os efeitos acima são os previstos em `data/items.py`. Os poderes definitivos na mesa do Boss são a **#25** (@0guruzet), e os efeitos protótipo no motor são a **#14** (@0guruzet). O overlay do inventário é a **#18** (@0guruzet), na PR #68.

---

## ⌨️ Controles

### No menu e nas telas finais

| Ação | Teclado | Mouse |
|------|---------|-------|
| Escolher a opção | `↑` `↓` | Passar o mouse sobre a opção |
| Confirmar | `Enter` | Clique na opção |
| Voltar de **Controles / Como Jogar** | `Esc` | — |

O menu tem **Jogar**, **Controles / Como Jogar** e **Sair**. As telas de vitória e derrota têm **Jogar Novamente** e **Voltar ao Menu Inicial**.

### No bar

| Ação | Teclado | Mouse |
|------|---------|-------|
| Andar | `W` `A` `S` `D` ou setas | Clique no destino |
| Interagir (mesa, NPC, Ovudo) | `E` ou `Enter` | Clique no objeto |
| Abrir o inventário | `I` | Botão **[I] Inventário** |

### Nos diálogos

| Ação | Teclado | Mouse |
|------|---------|-------|
| Avançar a fala | `Espaço` ou `Enter` | Clique na caixa ou no botão **Avançar** |
| Pular o diálogo | `Esc` | Botão **Pular >>** |

### Na mesa de truco

> ⏳ Pendente:
> - jogar cartas, pedir truco e responder apostas: **#20** (@willianabeatriz), na PR #67;
> - sinais para o parceiro: **#21** (@willianabeatriz), na PR #65.

### Áudio

> ⏳ Pendente: **#46** (@jva2-cyber), na **PR #73**, aguardando aprovação.

---

## 🏗️ Arquitetura (Orientação a Objetos)

```
o-bar-do-truco/
├── main.py              # ponto de entrada: cria o SceneManager e roda o loop do jogo
├── core/                # regras e estado, sem desenho na tela
│   ├── settings.py      # constantes (tela, FPS, tamanho dos tiles)
│   ├── game_state.py    # GameState: moedas, mesas vencidas, Boss liberado
│   ├── inventory.py     # Inventory: guarda e usa os itens especiais
│   └── truco/           # motor do Truco Paulista 2v2
├── scenes/              # telas do jogo
│   ├── manager.py       # SceneManager, SceneState e a classe base Scene
│   ├── main_menu.py     # MainMenuScene: menu inicial (e a base OptionsScene)
│   ├── bar_map.py       # BarMapScene: exploração do bar
│   ├── dialogue.py      # DialogueScene: caixas de diálogo com retrato
│   ├── truco_match.py   # TrucoScene: mesa de truco 2v2
│   ├── end_screen.py    # EndScreenScene: telas de vitória e derrota
│   └── placeholders.py  # telas provisórias
├── ui/                  # aparência
│   ├── theme.py         # cores
│   ├── assets_loader.py # AssetLoader: cartas, sprites, retratos e ícones
│   ├── card_art.py      # desenho das cartas
│   └── pixel_art.py     # desenhos em pixel art gerados por código
├── data/                # conteúdo do jogo
│   ├── tables.py        # TableConfig: mesas, parceiros e adversários
│   ├── items.py         # Item: catálogo dos itens especiais
│   └── dialogues/       # roteiros em JSON e o carregador (DialogueScript)
├── tools/               # gerar_arte.py: gera os PNGs de assets/ a partir do pixel_art.py
└── assets/              # imagens (cartas, sprites, retratos)
```

### Classes principais

| Classe | Arquivo | Responsabilidade |
|--------|---------|------------------|
| `SceneManager` | `scenes/manager.py` | Troca as cenas e repassa eventos, atualização e desenho para a cena ativa. |
| `Scene` | `scenes/manager.py` | Classe base: toda cena implementa `on_enter`, `on_exit`, `handle_events`, `update` e `draw`. |
| `BarMapScene` | `scenes/bar_map.py` | Salão do bar, colisões, HUD de moedas e itens, e interação com mesas. |
| `Player`, `Interactable`, `Obstacle` | `scenes/bar_map.py` | Sprites do bar: Gartô, mesas e NPCs, paredes e balcão. |
| `OptionsScene` | `scenes/main_menu.py` | Base das telas com título, texto e opções navegáveis por teclado e mouse. |
| `MainMenuScene` | `scenes/main_menu.py` | Menu inicial: Jogar, Controles / Como Jogar e Sair. |
| `DialogueScene` | `scenes/dialogue.py` | Mostra as falas com retrato e segue para a próxima cena. |
| `TrucoScene` | `scenes/truco_match.py` | Mesa de truco 2v2: jogadores, cartas, vira, placar e aposta na tela. |
| `EndScreenScene` | `scenes/end_screen.py` | Telas de vitória e derrota, com Jogar Novamente e Voltar ao Menu Inicial. |
| `GameState` | `core/game_state.py` | Progresso da partida: moedas, mesas vencidas e Boss liberado. |
| `Inventory` | `core/inventory.py` | Guarda os itens especiais e aplica os efeitos. |
| `PaulistaTrucoEngine` | `core/truco/paulista_engine.py` | Regras do Truco Paulista 2v2: vazas, pontos, apostas, mão de 11 e mão de ferro. |
| `Card`, `PaulistaDeck` | `core/truco/cards.py`, `core/truco/deck.py` | Cartas, baralho de 40 cartas, vira e manilha. |
| `BetManager` | `core/truco/betting.py` | Pedidos de truco, seis, nove e doze. |
| `TrucoBotPolicy` | `core/truco/bot_policy.py` | Decisões dos bots (parceiro, adversários e Boss). |
| `TableConfig` | `data/tables.py` | Configuração de cada mesa: jogadores, blefe, falas e recompensa. |
| `Item` | `data/items.py` | Item especial: nome, mesa de origem e tipo de efeito. |
| `DialogueScript` | `data/dialogues/dialogue_loader.py` | Lê e valida os roteiros em JSON. |
| `AssetLoader` | `ui/assets_loader.py` | Carrega as imagens e desenha uma versão por código quando falta o PNG. |

---

## 📋 Requisitos do projeto

- [x] Ambiente 2D interativo: o salão do bar, com mesas, NPC e o Sr. Ovudo Dumpty
- [x] Personagem controlado pelo usuário: Gartô, pelo teclado ou pelo mouse
- [x] No mínimo **3 tipos distintos** de objetos coletáveis: Óculos de Raio-X, Cachaça da Casa e Baralho Marcado
- [x] Contador de itens coletados por tipo, exibido ao usuário: HUD no topo da tela do bar
- [x] Código estruturado com **Orientação a Objetos**: veja a seção de arquitetura
- [x] Desenvolvido exclusivamente em **Python**

## 🛠️ Tecnologias

| Ferramenta | Justificativa |
|------------|---------------|
| **Python** | Linguagem exigida pela disciplina. |
| **PyGame** | Biblioteca voltada para jogos 2D, com suporte a renderização de imagens, captura de teclado, detecção de colisão e controle do loop do jogo. É amplamente documentada e tradicionalmente usada na disciplina. |
| **Git e GitHub** | Versionamento do código e colaboração entre os membros da equipe por meio de branches e pull requests. |

## 👥 Equipe

| Nome | Login |
|------|-------|
| Caio Manoel Tenório de Araújo | cmta |
| José Vinícius Albino | jva2 |
| Lucas de Oliveira Bernardino | lob |
| Maria Fernanda Soares dos Santos | mfss |
| Natália Santos Bourbon de Oliveira | nsbo |
| Williana Beatriz Gomes dos Santos | wbgs |
