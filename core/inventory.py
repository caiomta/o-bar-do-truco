#inventário do jogador, não depende de pygame
#a UI só lê daqui e chama os métodos

#contrato com o motor de truco (issue #6):
#o objeto "motor" passado pro usar_item() precisa ter estes 3 métodos:
#  motor.revelar_carta() -> revela uma carta de um adversário
#  motor.anular_truco() -> cancela o truco pedido pelo adversário
#  motor.trocar_vira() -> troca a vira da rodada
#cada um retorna True se o efeito funcionou e False se não dava pra usar agora

from data.itens import EFEITO_REVELAR_CARTA, EFEITO_ANULAR_TRUCO, EFEITO_TROCAR_VIRA

##### Configurações #####

CAPACIDADE_MAXIMA = 3 #o jogador só carrega 3 itens

#liga cada tipo de efeito ao nome do método do motor que executa ele (os "hooks")
HOOKS_DE_EFEITO = {
    EFEITO_REVELAR_CARTA: "revelar_carta",
    EFEITO_ANULAR_TRUCO: "anular_truco",
    EFEITO_TROCAR_VIRA: "trocar_vira",
}

##### Classe Inventory #####

class Inventory:
    def __init__(self):
        self.itens = {} #dicionário {id_do_item: Item}, facilita achar um item pelo id

    def adicionar_item(self, item):
        #recusa se o inventário estiver cheio ou se o item já estiver guardado
        if len(self.itens) >= CAPACIDADE_MAXIMA or item.id in self.itens:
            return False
        self.itens[item.id] = item
        return True

    def listar_itens(self):
        #devolve todos os itens numa lista, a UI usa isso pra desenhar o inventário
        return list(self.itens.values())

    def contagem(self):
        #conta quantos itens ainda não foram usados (pro contador na tela)
        disponiveis = 0
        for item in self.itens.values():
            if not item.consumido:
                disponiveis += 1
        return {"coletados": len(self.itens), "disponiveis": disponiveis}

    def pode_usar(self, id_item):
        #só pode usar se o jogador tiver o item e ele ainda não tiver sido gasto
        item = self.itens.get(id_item) #get devolve None se o id não existir, em vez de dar erro
        return item is not None and not item.consumido

    def usar_item(self, id_item, motor):
        if not self.pode_usar(id_item):
            return False
        item = self.itens[id_item]

        #descobre qual método do motor chamar e chama ele
        nome_metodo = HOOKS_DE_EFEITO[item.tipo_efeito]
        metodo = getattr(motor, nome_metodo) #getattr pega o método do objeto pelo nome (string)
        funcionou = metodo()

        #só gasta o item se o motor disser que o efeito funcionou
        if funcionou:
            item.consumido = True
        return funcionou
