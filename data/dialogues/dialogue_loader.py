"""Carrega e valida roteiros de diálogo armazenados em `data/dialogues/*.json`.

Esquema esperado de cada arquivo (sem comentários, JSON puro):

.. code-block:: json

    {
        "id_cena": "introducao",
        "proxima_cena": "bar_map",
        "falas": [
            {
                "personagem": "Gartô",
                "texto": "Cinco mil reais...",
                "retrato": "garto",
                "expressao": "preocupado"
            }
        ]
    }

- `id_cena` (obrigatório): deve ser igual ao nome do arquivo sem `.json`.
- `proxima_cena` (opcional, `str | null`): valor de um `SceneState` (ex.: `"bar_map"`).
  A chave antiga `proxima_acao` também é aceita.
- `falas` (obrigatório): lista não vazia; `personagem` e `texto` são obrigatórios,
  `retrato` e `expressao` são opcionais (`str | null`).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

DIALOGUES_DIR: Path = Path(__file__).resolve().parent

_VALID_ID = re.compile(r'^[a-z0-9_]+$')


class DialogueFormatError(ValueError):
    """Erro levantado quando um roteiro não segue o esquema esperado."""


@dataclass(frozen=True, slots=True)
class DialogueLine:
    """Uma fala individual exibida na caixa de diálogo."""

    speaker: str
    text: str
    portrait: str | None = None
    expression: str | None = None


@dataclass(frozen=True, slots=True)
class DialogueScript:
    """Roteiro completo de uma cutscene ou diálogo."""

    dialogue_id: str
    lines: tuple[DialogueLine, ...]
    next_scene: str | None = None


def load_dialogue(dialogue_id: str, folder: Path = DIALOGUES_DIR) -> DialogueScript:
    """Lê `<folder>/<dialogue_id>.json` e devolve o roteiro validado.

    Args:
        dialogue_id: Identificador do roteiro em `snake_case` (nome do arquivo sem `.json`).
        folder: Pasta onde os roteiros estão; útil para testes.

    Returns:
        Roteiro validado e imutável.

    Raises:
        DialogueFormatError: Se o identificador for inválido, o arquivo não for JSON
            válido ou o conteúdo não seguir o esquema.
        FileNotFoundError: Se não existir arquivo para o identificador informado.
    """
    if not _VALID_ID.match(dialogue_id):
        raise DialogueFormatError(
            f'Identificador de diálogo inválido: {dialogue_id!r} (use apenas a-z, 0-9 e _).'
        )

    path = folder / f'{dialogue_id}.json'
    if not path.is_file():
        raise FileNotFoundError(f'Roteiro de diálogo não encontrado: {path}')

    try:
        with path.open(encoding='utf-8') as file:
            data = json.load(file)
    except json.JSONDecodeError as error:
        raise DialogueFormatError(
            f'{path.name}: JSON inválido na linha {error.lineno}, coluna {error.colno} '
            f'({error.msg}). Lembre que JSON não aceita comentários.'
        ) from error

    script = parse_dialogue(data, source=path.name)
    if script.dialogue_id != dialogue_id:
        raise DialogueFormatError(
            f'{path.name}: "id_cena" é {script.dialogue_id!r}, mas deveria ser {dialogue_id!r} '
            '(igual ao nome do arquivo).'
        )
    return script


def list_dialogues(folder: Path = DIALOGUES_DIR) -> list[str]:
    """Lista os identificadores de todos os roteiros disponíveis, em ordem alfabética.

    Args:
        folder: Pasta onde os roteiros estão.

    Returns:
        Identificadores (nomes de arquivo sem `.json`).
    """
    return sorted(path.stem for path in folder.glob('*.json'))


def parse_dialogue(data: object, source: str = '<roteiro>') -> DialogueScript:
    """Valida um roteiro já decodificado do JSON e o converte em `DialogueScript`.

    Args:
        data: Objeto retornado por `json.load`.
        source: Nome usado nas mensagens de erro (normalmente o nome do arquivo).

    Returns:
        Roteiro validado e imutável.

    Raises:
        DialogueFormatError: Se algum campo obrigatório estiver ausente ou com tipo errado.
    """
    if not isinstance(data, dict):
        raise DialogueFormatError(f'{source}: o roteiro precisa ser um objeto JSON ({{...}}).')

    dialogue_id = _required_str(data, 'id_cena', source)
    if not _VALID_ID.match(dialogue_id):
        raise DialogueFormatError(
            f'{source}: "id_cena" inválido: {dialogue_id!r} (use apenas a-z, 0-9 e _).'
        )

    next_key = 'proxima_cena' if 'proxima_cena' in data else 'proxima_acao'
    next_scene = _optional_str(data, next_key, source)

    raw_lines = data.get('falas')
    if not isinstance(raw_lines, list) or not raw_lines:
        raise DialogueFormatError(f'{source}: "falas" precisa ser uma lista com ao menos 1 fala.')

    lines: list[DialogueLine] = []
    for number, raw_line in enumerate(raw_lines, start=1):
        where = f'{source}, fala {number}'
        if not isinstance(raw_line, dict):
            raise DialogueFormatError(f'{where}: cada fala precisa ser um objeto JSON ({{...}}).')
        lines.append(
            DialogueLine(
                speaker=_required_str(raw_line, 'personagem', where),
                text=_required_str(raw_line, 'texto', where),
                portrait=_optional_str(raw_line, 'retrato', where),
                expression=_optional_str(raw_line, 'expressao', where),
            )
        )

    return DialogueScript(dialogue_id=dialogue_id, lines=tuple(lines), next_scene=next_scene)


def _required_str(data: dict[str, object], key: str, where: str) -> str:
    """Retorna `data[key]` garantindo que é um texto não vazio."""
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DialogueFormatError(f'{where}: "{key}" é obrigatório e precisa ser um texto.')
    return value.strip()


def _optional_str(data: dict[str, object], key: str, where: str) -> str | None:
    """Retorna `data[key]` se for texto não vazio, `None` se ausente/nulo."""
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise DialogueFormatError(f'{where}: "{key}" precisa ser um texto ou null.')
    return value.strip()
