"""Define o esquema dos itens coletáveis e os itens iniciais do jogo."""

# esquema dos itens coletáveis + os 3 itens de exemplo
# cada item é ganho numa mesa preliminar e usado depois na mesa do Boss
# esse arquivo não usa pygame: é só dado

##### Tipos de efeito #####

# são os "ganchos" que o motor de truco precisa saber executar
EFEITO_REVELAR_CARTA = 'revelar_carta'  # mostra uma carta de um adversário
EFEITO_ANULAR_TRUCO = 'anular_truco'  # cancela um pedido de truco do adversário
EFEITO_TROCAR_VIRA = 'trocar_vira'  # troca a vira da rodada

# lista com todos os efeitos válidos, usada pra conferir se o item foi criado certo
TIPOS_DE_EFEITO = [EFEITO_REVELAR_CARTA, EFEITO_ANULAR_TRUCO, EFEITO_TROCAR_VIRA]


class Item:
    """Representa um item coletável de uso único utilizado na mesa do Boss."""

    def __init__(self, id, nome, descricao, mesa_origem, tipo_efeito):
        """Inicializa um item coletável com seus atributos e estado inicial.

        Args:
            id: identificador único do item.
            nome: nome exibido na interface do jogo.
            descricao: texto explicando o efeito do item.
            mesa_origem: número da mesa preliminar em que o item é obtido.
            tipo_efeito: identificador do efeito, pertencente a `TIPOS_DE_EFEITO`.

        Raises:
            ValueError: se `tipo_efeito` não for um efeito válido.
        """
        if tipo_efeito not in TIPOS_DE_EFEITO:
            raise ValueError(f'Efeito desconhecido: {tipo_efeito}')
        self.id = id  # identificador único, ex: "oculos_nerd"
        self.nome = nome  # nome que aparece na tela
        self.descricao = descricao  # texto explicando o poder
        self.mesa_origem = mesa_origem  # em qual mesa preliminar ele é ganho (1, 2 ou 3)
        self.tipo_efeito = tipo_efeito  # um dos TIPOS_DE_EFEITO
        self.consumido = False  # vira True depois de usado: cada item é de uso único

    def __repr__(self):
        """Retorna uma representação legível do item e seu estado de uso.

        Returns:
            String formatada com o id e a disponibilidade do item.
        """
        # só deixa o print do item mais legível na hora de testar
        estado = 'usado' if self.consumido else 'disponível'
        return f'<Item {self.id} ({estado})>'


def criar_itens_iniciais():
    """Cria a lista padrão com os três itens coletáveis iniciais do jogo.

    Returns:
        Lista contendo as instâncias iniciais de `Item`.
    """
    # nomes e textos são provisórios, dá pra trocar à vontade
    return [
        Item(
            id='oculos_nerd',
            nome='Óculos de Raio-X do Nerd',
            descricao='Revela uma carta da mão de um adversário.',
            mesa_origem=1,
            tipo_efeito=EFEITO_REVELAR_CARTA,
        ),
        Item(
            id='cachaca_casa',
            nome='Cachaça da Casa',
            descricao='Anula um pedido de truco do adversário.',
            mesa_origem=2,
            tipo_efeito=EFEITO_ANULAR_TRUCO,
        ),
        Item(
            id='baralho_marcado',
            nome='Baralho Marcado',
            descricao='Troca a vira da rodada atual.',
            mesa_origem=3,
            tipo_efeito=EFEITO_TROCAR_VIRA,
        ),
    ]
