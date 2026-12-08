########### carrega os roteiros 

######### carregar_dialogo("introducao") vai encontrar o arquivo data/dialogues/introducao.json

import json
from pathlib import Path

PASTA_DIALOGOS = Path(__file__).resolve().parent / "data" / "dialogues"

######### monta o nome do arquivo e vai ler o roteiro

def carregar_dialogo(id_cena):
    caminho = PASTA_DIALOGOS / f"{id_cena}.json"
    with caminho.open(encoding="utf-8") as arquivo:
        return json.load(arquivo)
