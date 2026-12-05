"""Gerencia o inventário de coletáveis e o contrato de hooks com o motor."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from data.items import EffectType, Item

MAX_CAPACITY: int = 3

type EffectContext = dict[str, object]

EFFECT_HOOKS: dict[EffectType, str] = {
    EffectType.REVEAL_CARD: 'reveal_card',
    EffectType.CANCEL_TRUCO: 'cancel_truco',
    EffectType.SWAP_VIRA: 'swap_vira',
}


@dataclass(frozen=True)
class EffectResult:
    """Representa o resultado estruturado da ativação de um item na partida."""

    success: bool
    effect_type: EffectType | None = None
    message: str = ''
    data: dict[str, object] = field(default_factory=dict)


class TrucoEffectHooks(Protocol):
    """Contrato dos hooks de efeito que o motor de truco deve implementar."""

    def reveal_card(self, context: EffectContext) -> EffectResult:
        """Revela uma carta adversária na rodada atual.

        Args:
            context: Dicionário com parâmetros contextuais da jogada.

        Returns:
            `EffectResult` indicando sucesso ou motivo da recusa e dados da carta.
        """

    def cancel_truco(self, context: EffectContext) -> EffectResult:
        """Anula um pedido de aumento de truco pendente.

        Args:
            context: Dicionário com parâmetros contextuais da aposta.

        Returns:
            `EffectResult` indicando se foi possível anular a aposta.
        """

    def swap_vira(self, context: EffectContext) -> EffectResult:
        """Troca a carta vira da mão atual.

        Args:
            context: Dicionário com parâmetros contextuais da rodada.

        Returns:
            `EffectResult` com o resultado da operação e dados da nova vira.
        """


class Inventory:
    """Gerencia até `MAX_CAPACITY` itens coletáveis obtidos nas mesas preliminares."""

    def __init__(self, max_capacity: int = MAX_CAPACITY) -> None:
        """Inicializa o inventário vazio com a capacidade máxima informada.

        Args:
            max_capacity: Quantidade máxima de itens suportada pelo inventário.

        Raises:
            ValueError: Se `max_capacity` não for um inteiro positivo.
        """
        if isinstance(max_capacity, bool) or not isinstance(max_capacity, int) or max_capacity <= 0:
            raise ValueError('A capacidade máxima do inventário deve ser um inteiro positivo.')

        self._max_capacity: int = max_capacity
        self._items: dict[str, Item] = {}

    @property
    def max_capacity(self) -> int:
        """Retorna a capacidade máxima de itens do inventário."""
        return self._max_capacity

    @property
    def count(self) -> int:
        """Retorna a quantidade total de itens coletados no inventário."""
        return len(self._items)

    @property
    def available_count(self) -> int:
        """Retorna a quantidade de itens ainda disponíveis para uso."""
        return sum(1 for item in self._items.values() if item.is_available)

    @property
    def is_full(self) -> bool:
        """Indica se o inventário atingiu sua capacidade máxima."""
        return len(self._items) >= self._max_capacity

    def add_item(self, item: Item) -> bool:
        """Adiciona um item ao inventário se houver espaço e o ID não for repetido.

        Args:
            item: Instância de `Item` a ser armazenada no inventário.

        Returns:
            `True` se o item foi adicionado, `False` se estiver cheio ou duplicado.

        Raises:
            TypeError: Se `item` não for uma instância de `Item`.
        """
        if not isinstance(item, Item):
            raise TypeError('O inventário aceita apenas instâncias de Item.')

        if self.is_full or item.id in self._items:
            return False

        self._items[item.id] = item
        return True

    def get_item(self, item_id: str) -> Item | None:
        """Busca um item pelo identificador no inventário.

        Args:
            item_id: Identificador único do item.

        Returns:
            A instância de `Item` encontrada ou `None` se não existir.
        """
        return self._items.get(item_id)

    def list_items(self) -> list[Item]:
        """Retorna todos os itens do inventário na ordem em que foram coletados.

        Returns:
            Nova lista contendo todos os itens armazenados.
        """
        return list(self._items.values())

    def list_available_items(self) -> list[Item]:
        """Retorna apenas os itens que ainda não foram consumidos.

        Returns:
            Lista contendo somente os itens disponíveis para uso.
        """
        return [item for item in self._items.values() if item.is_available]

    def can_use(self, item_id: str) -> bool:
        """Verifica se o item existe no inventário e está disponível para uso.

        Args:
            item_id: Identificador único do item consultado.

        Returns:
            `True` se o item existir e ainda não tiver sido consumido.
        """
        item = self._items.get(item_id)
        return item is not None and item.is_available

    def use_item(
        self,
        item_id: str,
        executor: TrucoEffectHooks,
        context: EffectContext | None = None,
    ) -> EffectResult:
        """Aciona o hook correspondente a um item e o consome em caso de sucesso.

        Args:
            item_id: Identificador do item a ser ativado.
            executor: Objeto do motor que implementa `TrucoEffectHooks`.
            context: Contexto opcional repassado como cópia rasa ao hook.

        Returns:
            `EffectResult` com o desfecho da ativação do item.

        Raises:
            NotImplementedError: Se `executor` não implementar o hook esperado.
            TypeError: Se o hook retornar um valor que não seja `EffectResult`.
        """
        item = self._items.get(item_id)
        if item is None:
            return EffectResult(
                success=False,
                effect_type=None,
                message=f'Item {item_id} não encontrado no inventário.',
            )

        if item.consumed:
            return EffectResult(
                success=False,
                effect_type=item.effect_type,
                message=f'Item {item.name} já foi consumido.',
            )

        hook_name = EFFECT_HOOKS[item.effect_type]
        hook = getattr(executor, hook_name, None)
        if not callable(hook):
            raise NotImplementedError(f'Executor não implementa o hook {hook_name}.')

        payload: EffectContext = dict(context) if context is not None else {}
        result = hook(payload)
        if not isinstance(result, EffectResult):
            raise TypeError(f'O hook {hook_name} deve retornar EffectResult.')

        if result.success:
            item.consumed = True

        return result

    def summary(self) -> dict[str, int]:
        """Retorna um resumo numérico do estado atual do inventário.

        Returns:
            Dicionário com as chaves `'collected'`, `'available'` e `'capacity'`.
        """
        return {
            'collected': self.count,
            'available': self.available_count,
            'capacity': self._max_capacity,
        }

    def clear(self) -> None:
        """Remove todos os itens do inventário, reiniciando a coleção."""
        self._items.clear()
