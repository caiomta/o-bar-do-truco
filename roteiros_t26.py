"""roteiro dos diálogos do Bar do Truco"""

from dialogue_loader_t17 import carregar_roteiro

MESAS = {1, 2, 3}


class RoteirosCampanha:
    def __init__(self):
        self.mesas_vencidas = set()

    def introducao(self):
        roteiro = carregar_roteiro("introducao.json")
        self.mesas_vencidas.clear()
        return roteiro

    def antes_da_mesa(self, mesa):
        self._validar_mesa(mesa)
        return carregar_roteiro(f"mesa_{mesa}_pre.json")

    def depois_da_mesa(self, mesa, venceu):
        self._validar_mesa(mesa)
        resultado = "vitoria" if venceu else "derrota"
        roteiro = carregar_roteiro(f"mesa_{mesa}_pos_{resultado}.json")
        if venceu:
            self.mesas_vencidas.add(mesa)
        return roteiro

    def acesso_ao_boss(self):
        estado = "liberado" if self.mesas_vencidas == MESAS else "bloqueado"
        return carregar_roteiro(f"boss_{estado}.json")

    def depois_do_boss(self, venceu):
        if self.mesas_vencidas != MESAS:
            raise ValueError("Vença as três mesas para enfrentar o dono do bar.")
        return carregar_roteiro("vitoria.json" if venceu else "derrota.json")

    @staticmethod
    def _validar_mesa(mesa):
        if type(mesa) is not int or mesa not in MESAS:
            raise ValueError("A mesa deve ser 1, 2 ou 3.")
