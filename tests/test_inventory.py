#teste rápido do inventário, sem pygame
#rodar da raiz do projeto com: python -m tests.test_inventory

from core.inventory import Inventory
from data.itens import criar_itens_iniciais

##### Motor de mentira #####

#finge ser o motor de truco só pra testar o inventário sem precisar do jogo pronto
class MotorFalso:
    def __init__(self):
        self.chamadas = [] #guarda quais efeitos foram chamados, pra conferir no final

    def revelar_carta(self):
        self.chamadas.append("revelar_carta")
        return True

    def anular_truco(self):
        self.chamadas.append("anular_truco")
        return False #simula "não tem truco pra anular agora"

    def trocar_vira(self):
        self.chamadas.append("trocar_vira")
        return True

##### Teste #####

def testar():
    #assert para o programa com erro se a condição for falsa
    inv = Inventory()
    itens = criar_itens_iniciais()

    #os 3 itens cabem
    for item in itens:
        assert inv.adicionar_item(item)
    assert inv.contagem() == {"coletados": 3, "disponiveis": 3}

    #não cabe um 4º item, nem item repetido
    assert not inv.adicionar_item(itens[0])

    motor = MotorFalso()

    #usar funciona e gasta o item
    assert inv.usar_item("oculos_nerd", motor)
    assert not inv.pode_usar("oculos_nerd")
    assert not inv.usar_item("oculos_nerd", motor) #não dá pra usar 2 vezes

    #se o motor recusar, o item não é gasto
    assert not inv.usar_item("cachaca_casa", motor)
    assert inv.pode_usar("cachaca_casa")

    #item que o jogador não tem
    assert not inv.pode_usar("item_inexistente")

    assert inv.contagem() == {"coletados": 3, "disponiveis": 2}
    print("Tudo certo! Chamadas no motor:", motor.chamadas)

##### Início do programa #####

if __name__ == "__main__":
    testar()
