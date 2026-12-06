"""Testes unitários para o gerenciamento de inventário e despacho de hooks."""

from __future__ import annotations

import unittest

from core.inventory import (
    EFFECT_HOOKS,
    MAX_CAPACITY,
    EffectContext,
    EffectResult,
    Inventory,
)
from data.items import EffectType, create_placeholder_items


class FakeTrucoEngine:
    """Dublê de motor de truco que implementa o protocolo de hooks de efeito."""

    def __init__(self) -> None:
        """Inicializa o histórico de chamadas e resultados configuráveis."""
        self.calls: list[tuple[str, EffectContext]] = []
        self.results: dict[EffectType, EffectResult] = {
            EffectType.REVEAL_CARD: EffectResult(
                success=True,
                effect_type=EffectType.REVEAL_CARD,
                message='Carta adversária revelada com sucesso.',
                data={'player': 1, 'card': '4P'},
            ),
            EffectType.CANCEL_TRUCO: EffectResult(
                success=True,
                effect_type=EffectType.CANCEL_TRUCO,
                message='Pedido de truco anulado.',
            ),
            EffectType.SWAP_VIRA: EffectResult(
                success=True,
                effect_type=EffectType.SWAP_VIRA,
                message='Vira trocada com sucesso.',
                data={'new_vira': '7C'},
            ),
        }

    def reveal_card(self, context: EffectContext) -> EffectResult:
        """Registra a chamada do hook `reveal_card` e retorna o resultado configurado."""
        self.calls.append(('reveal_card', dict(context)))
        context['mutated_by_hook'] = True
        return self.results[EffectType.REVEAL_CARD]

    def cancel_truco(self, context: EffectContext) -> EffectResult:
        """Registra a chamada do hook `cancel_truco` e retorna o resultado configurado."""
        self.calls.append(('cancel_truco', dict(context)))
        return self.results[EffectType.CANCEL_TRUCO]

    def swap_vira(self, context: EffectContext) -> EffectResult:
        """Registra a chamada do hook `swap_vira` e retorna o resultado configurado."""
        self.calls.append(('swap_vira', dict(context)))
        return self.results[EffectType.SWAP_VIRA]


class InventoryTests(unittest.TestCase):
    """Valida operações de armazenamento, consulta e limites do `Inventory`."""

    def test_inventory_starts_empty_with_default_max_capacity(self) -> None:
        """Verifica estado inicial vazio e capacidade máxima padrão de 3 itens."""
        inventory = Inventory()

        self.assertEqual(MAX_CAPACITY, 3)
        self.assertEqual(inventory.max_capacity, 3)
        self.assertEqual(inventory.count, 0)
        self.assertEqual(inventory.available_count, 0)
        self.assertFalse(inventory.is_full)
        self.assertEqual(inventory.list_items(), [])
        self.assertEqual(inventory.list_available_items(), [])
        self.assertEqual(inventory.summary(), {'collected': 0, 'available': 0, 'capacity': 3})

    def test_inventory_rejects_invalid_max_capacity(self) -> None:
        """Verifica que capacidades não positivas ou booleanas disparam `ValueError`."""
        for invalid_capacity in (0, -1, -5, True, False):
            with self.subTest(max_capacity=invalid_capacity), self.assertRaises(ValueError):
                Inventory(max_capacity=invalid_capacity)

    def test_add_item_accepts_up_to_capacity_and_rejects_overflow_or_duplicates(self) -> None:
        """Verifica limite de 3 itens, bloqueio de excedente e de IDs duplicados."""
        inventory = Inventory()
        items = create_placeholder_items()

        for item in items:
            self.assertTrue(inventory.add_item(item))

        self.assertEqual(inventory.count, 3)
        self.assertTrue(inventory.is_full)

        self.assertFalse(inventory.add_item(items[0].clone()))

        extra = items[0].clone()
        extra.id = 'fourth_item'
        self.assertFalse(inventory.add_item(extra))
        self.assertEqual(inventory.count, 3)

    def test_add_item_rejects_duplicate_id_when_not_full(self) -> None:
        """Verifica que um ID duplicado é recusado mesmo com espaço disponível."""
        inventory = Inventory()
        items = create_placeholder_items()

        self.assertTrue(inventory.add_item(items[0]))
        self.assertFalse(inventory.add_item(items[0].clone()))
        self.assertEqual(inventory.count, 1)

    def test_add_item_requires_item_instance(self) -> None:
        """Verifica que objetos fora do tipo `Item` disparam `TypeError`."""
        inventory = Inventory()
        with self.assertRaises(TypeError):
            inventory.add_item({'id': 'fake'})  # type: ignore[arg-type]

    def test_list_items_preserves_order_and_returns_defensive_copy(self) -> None:
        """Verifica ordenação de inserção e proteção contra mutação da lista retornada."""
        inventory = Inventory()
        items = create_placeholder_items()
        for item in items:
            inventory.add_item(item)

        listed = inventory.list_items()
        self.assertEqual([item.id for item in listed], [item.id for item in items])

        listed.clear()
        self.assertEqual(inventory.count, 3)

    def test_list_available_items_excludes_consumed_items(self) -> None:
        """Verifica filtragem de itens disponíveis e contagem de não consumidos."""
        inventory = Inventory()
        items = create_placeholder_items()
        for item in items:
            inventory.add_item(item)

        items[1].consumed = True

        available = inventory.list_available_items()
        self.assertEqual([item.id for item in available], [items[0].id, items[2].id])
        self.assertEqual(inventory.available_count, 2)
        self.assertEqual(inventory.summary(), {'collected': 3, 'available': 2, 'capacity': 3})

    def test_get_item_and_can_use_reflect_presence_and_consumption(self) -> None:
        """Verifica consulta por ID e verificação de disponibilidade para uso."""
        inventory = Inventory()
        items = create_placeholder_items()
        inventory.add_item(items[0])

        self.assertIs(inventory.get_item(items[0].id), items[0])
        self.assertIsNone(inventory.get_item('missing_item'))
        self.assertTrue(inventory.can_use(items[0].id))
        self.assertFalse(inventory.can_use('missing_item'))

        items[0].consumed = True
        self.assertFalse(inventory.can_use(items[0].id))

    def test_clear_empties_inventory(self) -> None:
        """Verifica que `clear` remove todos os itens armazenados."""
        inventory = Inventory()
        for item in create_placeholder_items():
            inventory.add_item(item)

        inventory.clear()
        self.assertEqual(inventory.count, 0)
        self.assertEqual(inventory.available_count, 0)
        self.assertFalse(inventory.is_full)
        self.assertEqual(inventory.list_items(), [])

    def test_effect_hooks_mapping_covers_all_effect_types(self) -> None:
        """Verifica se `EFFECT_HOOKS` mapeia todos os tipos de efeito oficiais."""
        self.assertEqual(
            EFFECT_HOOKS,
            {
                EffectType.REVEAL_CARD: 'reveal_card',
                EffectType.CANCEL_TRUCO: 'cancel_truco',
                EffectType.SWAP_VIRA: 'swap_vira',
            },
        )

    def test_use_item_dispatches_all_hooks_passes_context_copy_and_consumes(self) -> None:
        """Verifica despacho dos 3 hooks, cópia de contexto e consumo do item."""
        inventory = Inventory()
        items = create_placeholder_items()
        for item in items:
            inventory.add_item(item)

        engine = FakeTrucoEngine()
        context: EffectContext = {'target_player': 1}

        result_reveal = inventory.use_item('xray_glasses', engine, context=context)
        self.assertNotIn('mutated_by_hook', context)
        self.assertTrue(result_reveal.success)
        self.assertEqual(result_reveal.effect_type, EffectType.REVEAL_CARD)
        self.assertEqual(result_reveal.data, {'player': 1, 'card': '4P'})
        self.assertFalse(inventory.can_use('xray_glasses'))

        result_cancel = inventory.use_item('house_cachaca', engine)
        self.assertTrue(result_cancel.success)
        self.assertFalse(inventory.can_use('house_cachaca'))

        result_swap = inventory.use_item('marked_deck', engine, context={'round': 2})
        self.assertTrue(result_swap.success)
        self.assertFalse(inventory.can_use('marked_deck'))

        self.assertEqual(
            engine.calls,
            [
                ('reveal_card', {'target_player': 1}),
                ('cancel_truco', {}),
                ('swap_vira', {'round': 2}),
            ],
        )
        self.assertEqual(inventory.summary(), {'collected': 3, 'available': 0, 'capacity': 3})

    def test_use_item_does_not_consume_when_hook_returns_failure(self) -> None:
        """Verifica que falha lógica do hook mantém o item disponível para nova tentativa."""
        inventory = Inventory()
        for item in create_placeholder_items():
            inventory.add_item(item)

        engine = FakeTrucoEngine()
        engine.results[EffectType.CANCEL_TRUCO] = EffectResult(
            success=False,
            effect_type=EffectType.CANCEL_TRUCO,
            message='Não há pedido de truco pendente.',
        )

        failed = inventory.use_item('house_cachaca', engine)
        self.assertFalse(failed.success)
        self.assertTrue(inventory.can_use('house_cachaca'))

        engine.results[EffectType.CANCEL_TRUCO] = EffectResult(
            success=True,
            effect_type=EffectType.CANCEL_TRUCO,
            message='Truco anulado.',
        )
        succeeded = inventory.use_item('house_cachaca', engine)
        self.assertTrue(succeeded.success)
        self.assertFalse(inventory.can_use('house_cachaca'))

    def test_use_item_returns_failure_for_missing_or_consumed_item_without_calling_hook(
        self,
    ) -> None:
        """Verifica que item ausente ou já gasto falha sem acionar o motor."""
        inventory = Inventory()
        items = create_placeholder_items()
        inventory.add_item(items[0])
        engine = FakeTrucoEngine()

        missing_result = inventory.use_item('non_existent', engine)
        self.assertFalse(missing_result.success)
        self.assertIsNone(missing_result.effect_type)
        self.assertEqual(engine.calls, [])

        first_use = inventory.use_item(items[0].id, engine)
        self.assertTrue(first_use.success)
        self.assertEqual(len(engine.calls), 1)

        second_use = inventory.use_item(items[0].id, engine)
        self.assertFalse(second_use.success)
        self.assertEqual(second_use.effect_type, items[0].effect_type)
        self.assertEqual(len(engine.calls), 1)

    def test_use_item_raises_not_implemented_when_hook_is_missing_and_preserves_item(self) -> None:
        """Verifica erro explícito quando o executor não implementa o hook necessário."""

        class IncompleteEngine:
            """Executor incompleto sem os métodos de hook exigidos."""

        inventory = Inventory()
        items = create_placeholder_items()
        inventory.add_item(items[0])

        with self.assertRaises(NotImplementedError):
            inventory.use_item(items[0].id, IncompleteEngine())  # type: ignore[arg-type]

        self.assertTrue(inventory.can_use(items[0].id))

    def test_use_item_raises_type_error_on_invalid_hook_return_and_preserves_item(self) -> None:
        """Verifica proteção contra retorno inválido de hook sem consumir o item."""

        class InvalidReturnEngine:
            """Executor que retorna booleano em vez de `EffectResult`."""

            def reveal_card(self, context: EffectContext) -> EffectResult:
                """Retorna valor inválido propositalmente para o teste."""
                return True  # type: ignore[return-value]

        inventory = Inventory()
        items = create_placeholder_items()
        inventory.add_item(items[0])

        with self.assertRaises(TypeError):
            inventory.use_item(items[0].id, InvalidReturnEngine())  # type: ignore[arg-type]

        self.assertTrue(inventory.can_use(items[0].id))

    def test_use_item_propagates_hook_exception_without_consuming_item(self) -> None:
        """Verifica que exceção no motor propaga e não consome o item."""

        class BrokenEngine:
            """Executor que dispara erro inesperado ao executar o hook."""

            def reveal_card(self, context: EffectContext) -> EffectResult:
                """Simula falha interna no motor durante o efeito."""
                raise RuntimeError('Falha simulada no motor.')

        inventory = Inventory()
        items = create_placeholder_items()
        inventory.add_item(items[0])

        with self.assertRaises(RuntimeError):
            inventory.use_item(items[0].id, BrokenEngine())  # type: ignore[arg-type]

        self.assertTrue(inventory.can_use(items[0].id))


if __name__ == '__main__':
    unittest.main()
