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

1. **Exploração do bar:** o jogador controla Gartô pelo salão do bar...
2. **Partidas de truco:** Os níveis do jogo consistem nas mesas de truco. Ao chegar em uma mesa, Gartô enfrenta os adversários daquela mesa. Os itens coletados podem dar vantagens durante a partida.

Vencendo os 3 primeiros níveis, Gartô chega ao **desafio final** contra o dono do bar.

### 🪑 As mesas

| Fase | Adversário(s) | Descrição |
|------|---------------|-----------|
| Mesa 1 | <adversários> | <descrição> |
| Mesa 2 | <adversários> | <descrição> |
| Mesa 3 | <adversários> | <descrição> |
| **Desafio final** | **Sr. Ovudo Dumpty** | O dono do bar, um ovo malandro que adora um desafio. |

### 🍺 Coletáveis

| Item | Efeito |
|------|--------|
| <Item 1> | <efeito> |
| <Item 2> | <efeito> |
| <Item 3> | <efeito> |

---

## 📋 Requisitos do projeto

- [ ] Ambiente 2D interativo
- [ ] Personagem controlado pelo usuário
- [ ] No mínimo **3 tipos distintos** de objetos coletáveis
- [ ] Contador de itens coletados por tipo, exibido ao usuário
- [ ] Código estruturado com **Orientação a Objetos**
- [ ] Desenvolvido exclusivamente em **Python**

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
