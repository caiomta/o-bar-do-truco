# Ordem de força base do truco pauista:
# 4 < 5 < 6 < 7 < Q < J < K < A < 2 < 3

ORDEM_VALORES = ['4', '5', '6', '7', 'Q', 'J', 'K', 'A', '2', '3']

# Força dos naipes para as manilhas
# Ouros < Espadas < Copas < Paus/Zap

FORCAS_NAIPES = {'Ouros': 1, 'Espadas': 2, 'Copas': 3, 'Paus': 4}


class Carta:
    def __init__(self, valor: str, naipe: str):
        self.valor = valor  # Ex.:'4', '7, 'Q'
        self.naipe = naipe  # Ex.:'Ouros', 'Paus'

    def calcular_forca(self, valor_manilha: str) -> int:
        """Calcula a força da carta. Se for uma manilha, peso é alto (100+) e o naipe desempata (Paus > Copas > Espadas > Ouros)."""
        if self.valor == valor_manilha:
            return 100 + FORCAS_NAIPES[self.naipe]
        else:
            return ORDEM_VALORES.index(self.valor)

    def __repr__(self):
        """Representação da carta."""
        return f'{self.valor} de {self.naipe}'

