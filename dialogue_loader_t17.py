#### ESSE VAI LER O ROTEIRO DO DIALOGUE T17#### 

###### NÃO ESQUECER

import json
from pathlib import Path

PASTA_DATA = Path(__file__).resolve().parent / "data"


def carregar_roteiro(nome):
    with (PASTA_DATA / nome).open(encoding="utf-8") as arquivo:
        roteiro = json.load(arquivo)

    if not isinstance(roteiro, dict):
        raise ValueError("O roteiro precisa ser um objeto JSON.")

    falas = roteiro.get("falas")
    if not isinstance(falas, list) or not falas:
        raise ValueError("O roteiro precisa ter pelo menos uma fala.")



    for numero, fala in enumerate(falas, start=1):
        if not isinstance(fala, dict) or any(
            not isinstance(fala.get(campo), str) or not fala[campo].strip()
            for campo in ("personagem", "texto")/):
            raise ValueError(f"Fala {numero}: informe personagem e texto.")



    destino = roteiro.get("proxima_cena")
    if destino is not None and (not isinstance(destino, str) or not destino.strip()):
        raise ValueError("proxima_cena deve ser um nome de cena ou null.")

    return falas, destino
