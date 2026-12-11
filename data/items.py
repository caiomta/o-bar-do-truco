"""Define o esquema modular dos itens coletáveis e o catálogo oficial."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

PRELIMINARY_TABLES: tuple[int, ...] = (1, 2, 3)


class EffectType(StrEnum):
    """Tipos oficiais de efeito suportados pelos itens coletáveis na partida."""

    REVEAL_CARD = 'reveal_card'
    CANCEL_TRUCO = 'cancel_truco'
    SWAP_VIRA = 'swap_vira'


@dataclass
class Item:
    """Representa um item coletável de uso único obtido nas mesas preliminares."""

    id: str
    name: str
    description: str
    source_table: int
    effect_type: EffectType
    consumed: bool = False

    def __post_init__(self) -> None:
        """Valida os campos obrigatórios e normaliza o tipo de efeito do item.

        Raises:
            ValueError: Se algum texto estiver vazio, `source_table` for inválida
                ou `effect_type` não corresponder a um `EffectType` válido.
            TypeError: Se `consumed` não for um booleano.
        """
        for field_name, value in (
            ('id', self.id),
            ('name', self.name),
            ('description', self.description),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'O campo {field_name} do item deve ser um texto não vazio.')

        if isinstance(self.source_table, bool) or self.source_table not in PRELIMINARY_TABLES:
            raise ValueError(
                'A mesa de origem do item deve ser uma das mesas preliminares (1, 2 ou 3).'
            )

        if not isinstance(self.consumed, bool):
            raise TypeError('O campo consumed do item deve ser booleano.')

        try:
            self.effect_type = EffectType(self.effect_type)
        except ValueError as exc:
            raise ValueError(f'Tipo de efeito desconhecido: {self.effect_type}') from exc

    @property
    def is_available(self) -> bool:
        """Indica se o item ainda está disponível para uso na partida."""
        return not self.consumed

    def clone(self) -> Item:
        """Cria uma cópia independente do item preservando seus atributos atuais.

        Returns:
            Nova instância de `Item` com os mesmos valores deste item.
        """
        return Item(
            id=self.id,
            name=self.name,
            description=self.description,
            source_table=self.source_table,
            effect_type=self.effect_type,
            consumed=self.consumed,
        )


OFFICIAL_ITEMS: tuple[Item, ...] = (
    Item(
        id='xray_glasses',
        name='Óculos de Raio-X',
        description='Revela uma carta da mão de um adversário na rodada atual.',
        source_table=1,
        effect_type=EffectType.REVEAL_CARD,
    ),
    Item(
        id='house_cachaca',
        name='Cachaça da Casa',
        description='Anula um pedido de aumento de truco feito pelos adversários.',
        source_table=2,
        effect_type=EffectType.CANCEL_TRUCO,
    ),
    Item(
        id='marked_deck',
        name='Baralho Marcado',
        description='Troca a carta vira da rodada atual, mudando a manilha.',
        source_table=3,
        effect_type=EffectType.SWAP_VIRA,
    ),
)

_PLACEHOLDER_ITEMS: tuple[Item, ...] = OFFICIAL_ITEMS


def create_official_items() -> list[Item]:
    """Cria cópias independentes dos três itens oficiais do catálogo.

    Returns:
        Lista com os três itens coletáveis oficiais para a campanha e partidas.
    """
    return [item.clone() for item in OFFICIAL_ITEMS]


def create_placeholder_items() -> list[Item]:
    """Alias de compatibilidade que retorna cópias dos itens oficiais.

    Returns:
        Lista com os três itens coletáveis do catálogo oficial.
    """
    return create_official_items()


def get_table_item(source_table: int) -> Item:
    """Retorna uma nova instância do item correspondente a uma mesa preliminar.

    Args:
        source_table: Número da mesa preliminar de origem (1, 2 ou 3).

    Returns:
        Nova instância de `Item` associada à mesa informada.

    Raises:
        ValueError: Se `source_table` não corresponder a uma mesa preliminar válida.
    """
    if isinstance(source_table, bool) or source_table not in PRELIMINARY_TABLES:
        raise ValueError(f'Mesa preliminar inválida: {source_table}')

    for item in OFFICIAL_ITEMS:
        if item.source_table == source_table:
            return item.clone()

    raise ValueError(f'Nenhum item cadastrado para a mesa {source_table}.')
