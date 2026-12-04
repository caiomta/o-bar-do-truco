"""Define a classe responsável pelo gerenciamento do inventário do jogador."""

from data.itens import EFEITO_ANULAR_TRUCO, EFEITO_REVELAR_CARTA, EFEITO_TROCAR_VIRA

CAPACIDADE_MAXIMA = 3  # o jogador só carrega 3 itens

HOOKS_DE_EFEITO = {
    EFEITO_REVELAR_CARTA: 'revelar_carta',
    EFEITO_ANULAR_TRUCO: 'anular_truco',
    EFEITO_TROCAR_VIRA: 'trocar_vira',
}


class Inventory:
    """Gerencia os itens coletáveis do jogador durante a partida."""

    def __init__(self):
        """Inicializa o inventário vazio."""
        self.itens = {}  # dicionário {id_do_item: Item}, facilita achar um item pelo id

    def adicionar_item(self, item):
        """Adiciona um item ao inventário caso haja espaço e ele não esteja repetido.

        Args:
            item: instância de `Item` a ser adicionada ao inventário.

        Returns:
            `True` se o item foi adicionado, `False` se o inventário estiver cheio
            ou o item já existir.
        """
        # recusa se o inventário estiver cheio ou se o item já estiver guardado
        if len(self.itens) >= CAPACIDADE_MAXIMA or item.id in self.itens:
            return False
        self.itens[item.id] = item
        return True

    def listar_itens(self):
        """Retorna a lista de todos os itens presentes no inventário.

        Returns:
            Lista com os objetos `Item` armazenados no inventário.
        """
        return list(self.itens.values())

    def contagem(self):
        """Conta quantos itens foram coletados e quantos ainda estão disponíveis.

        Returns:
            Dicionário com as chaves `'coletados'` e `'disponiveis'`.
        """
        disponiveis = 0
        for item in self.itens.values():
            if not item.consumido:
                disponiveis += 1
        return {'coletados': len(self.itens), 'disponiveis': disponiveis}

    def pode_usar(self, id_item):
        """Verifica se um item existe no inventário e ainda não foi consumido.

        Args:
            id_item: identificador único do item.

        Returns:
            `True` se o item estiver disponível para uso, senão `False`.
        """
        item = self.itens.get(id_item)  # get devolve None se o id não existir, em vez de dar erro
        return item is not None and not item.consumido

    def usar_item(self, id_item, motor):
        """Utiliza um item do inventário e aplica seu efeito se possível.

        Args:
            id_item: identificador do item a ser utilizado.
            motor: motor do truco.

        Returns:
            `True` se foi possível utilizar o item, senão `False`.
        """
        # TODO: definir e implementar no motor as habilidades dos três ítens
        if not self.pode_usar(id_item):
            return False
        item = self.itens[id_item]

        # descobre qual método do motor chamar e chama ele
        nome_metodo = HOOKS_DE_EFEITO[item.tipo_efeito]
        metodo = getattr(motor, nome_metodo)  # getattr pega o método do objeto pelo nome (string)
        funcionou = metodo()

        # só gasta o item se o motor disser que o efeito funcionou
        if funcionou:
            item.consumido = True
        return funcionou
