---
title: Setup, Lint e CI
aliases:
  - Ambiente de Desenvolvimento
  - Ruff e CI
  - Como Executar
tags:
  - engenharia
  - setup
  - ci
  - ruff
source_files:
  - README.md
  - requirements.txt
  - ruff.toml
  - .github/workflows/ruff.yml
branch: main
commit: 455756c
---

# 🛠️ Setup, Padrões de Código (Ruff) e CI

> [!abstract] Resumo
> Guia de ambiente de desenvolvimento, dependências fixadas, regras estritas de lint/tipagem/docstrings via **Ruff** (`ruff.toml`) e verificação automática em Pull Requests via GitHub Actions.

Parte de [[00 - Índice (MOC)]] · Relacionado a [[Arquitetura Geral]] e [[Pontos de Atenção e Roadmap]].

---

## 💻 Requisitos e Execução

- **Python**: `3.12` (com módulo `venv` instalado; no Ubuntu/Mint: `sudo apt install python3.12-venv`).
- **Dependências (`requirements.txt`)**:
  - `pygame-ce==2.5.8` (Community Edition do Pygame)
  - `ruff==0.17.6` (linter e formatador)

### Passo a Passo Rápido
```bash
# 1. Criar e ativar o ambiente virtual
python3.12 -m venv .venv
source .venv/bin/activate          # Linux / macOS
# .venv\Scripts\Activate.ps1       # Windows (PowerShell)

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Executar o jogo
python main.py
```

### Comandos Úteis de Desenvolvimento
```bash
# Checagem de lint (idêntica ao CI)
ruff check --config ruff.toml .

# Checagem de formatação (idêntica ao CI)
ruff format --config ruff.toml --check .

# Exportar pixel art procedural ausente para assets/
python -m tools.gerar_arte
```

---

## 📏 Padrões de Código (`ruff.toml`)

O projeto impõe qualidade elevada de tipagem e documentação em todo o código Python:

| Configuração | Valor | Significado |
| --- | --- | --- |
| `target-version` | `"py312"` | Usa recursos modernos do Python 3.12 (ex.: `type Alias = ...`, `X \| Y`, `StrEnum`) |
| `line-length` | `100` | Largura máxima de linha de código e blocos de docstring |
| `quote-style` | `"single"` | Aspas simples padronizadas em strings |
| `indent-style` | `"space"` | Indentação com espaços |
| `docstring-code-format` | `true` | Formata também snippets dentro de docstrings |
| `pydocstyle.convention` | `"google"` | Docstrings obrigatórias no estilo Google (`Args:`, `Returns:`, `Raises:`) |
| `flake8-annotations` | `allow-star-arg-any = false`, `mypy-init-return = false` | **Type annotations obrigatórias** em funções e métodos (incluindo `-> None` em `__init__`) |

### Conjuntos de Regras Ativos (`select`)
- `E` / `W`: `pycodestyle` (estilo e largura de linha)
- `F`: `Pyflakes` (imports não usados, nomes indefinidos)
- `I`: `isort` (ordenação automática de imports)
- `UP`: `pyupgrade` (sintaxe moderna Python 3.12)
- `B`: `flake8-bugbear` (armadilhas e bugs comuns)
- `ANN`: `flake8-annotations` (anotações de tipo obrigatórias)
- `D`: `pydocstyle` (validação de docstrings — ignorando apenas `D203` e `D213` por conflito padrão com Google style)

---

## 🚦 Integração Contínua (`.github/workflows/ruff.yml`)

- **Gatilho**: todo `pull_request`.
- **Job `ruff`** (`ubuntu-latest`, Python `3.12`):
  1. Instala `ruff`.
  2. Executa `ruff check --config ruff.toml .`.
  3. Executa `ruff format --config ruff.toml --check .`.

> [!note] Ausência de suíte de testes automatizados na `main`
> Na branch `main` (`455756c`), não existe diretório `tests/` nem etapa de `pytest` no workflow de CI. Veja [[Pontos de Atenção e Roadmap]].

---

## 📎 Conexões
- Relacionados: [[00 - Índice (MOC)]] · [[Arquitetura Geral]] · [[Pixel Art, Cartas e Pipeline]] · [[Pontos de Atenção e Roadmap]]
