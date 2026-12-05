import random

from core.truco.carta import ORDEM_VALORES, Carta


class Baralho:
    """Baralho de truco paulista, com 40 cartas."""

    def __init__(self):
        """Criar o baralho e o embaralhar."""
        self.cartas = []
        self.vira = None
        self.valor_manilha = None
        self.resetar_e_embaralhar()

    def resetar_e_embaralhar(self):
        """Cria as 40 cartas e embaralha."""
        naipes = ['Ouros', 'Espadas', 'Copas', 'Paus']
        self.cartas = [Carta(valor, naipe) for valor in ORDEM_VALORES for naipe in naipes]
        random.shuffle(self.cartas)
        self.vira = None
        self.valor_manilha = None

    def virar(self):
        """Retira o vira do baralho e diz qual o valor da manilha(no truco paulista é a carta imediatamente superior à vira)."""
        self.vira = self.cartas.pop()
        self.valor_manilha = ORDEM_VALORES[(ORDEM_VALORES.index(self.vira.valor) + 1) % len(ORDEM_VALORES)]

        return self.vira

    def distribuir(self, qtd_jogadores: int, cards_por_jogador: int = 3):
        """Três cartas para cada jogador."""
        maos = []
        for _ in range(qtd_jogadores):
            mao = [self.cartas.pop() for _ in range(cards_por_jogador)]
            maos.append(mao)
        return maos
