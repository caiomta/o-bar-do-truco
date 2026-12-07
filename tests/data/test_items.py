"""Testes unitários para o esquema modular de itens coletáveis."""

from __future__ import annotations

import unittest

from data.items import (
    EffectType,
    Item,
    create_placeholder_items,
    get_table_item,
)


class ItemSchemaTests(unittest.TestCase):
    """Valida o esquema de `Item`, `EffectType` e o catálogo placeholder."""

    def test_effect_type_defines_expected_members_and_string_values(self) -> None:
        """Verifica os membros e valores em string do enum `EffectType`."""
        expected = {
            'REVEAL_CARD': 'reveal_card',
            'CANCEL_TRUCO': 'cancel_truco',
            'SWAP_VIRA': 'swap_vira',
        }
        self.assertEqual({member.name: member.value for member in EffectType}, expected)
        self.assertIsInstance(EffectType.REVEAL_CARD, str)

    def test_item_stores_attributes_and_initial_availability(self) -> None:
        """Verifica que `Item` inicializa atributos e disponibilidade corretamente."""
        item = Item(
            id='test_item',
            name='Item de Teste',
            description='Descrição de teste do item.',
            source_table=1,
            effect_type=EffectType.REVEAL_CARD,
        )
        self.assertEqual(item.id, 'test_item')
        self.assertEqual(item.name, 'Item de Teste')
        self.assertEqual(item.description, 'Descrição de teste do item.')
        self.assertEqual(item.source_table, 1)
        self.assertEqual(item.effect_type, EffectType.REVEAL_CARD)
        self.assertFalse(item.consumed)
        self.assertTrue(item.is_available)

        item.consumed = True
        self.assertFalse(item.is_available)

    def test_item_coerces_valid_string_to_effect_type(self) -> None:
        """Verifica a conversão de string válida para `EffectType`."""
        item = Item(
            id='string_effect',
            name='Item com Efeito em String',
            description='Converte string para enum.',
            source_table=2,
            effect_type='cancel_truco',  # type: ignore[arg-type]
        )
        self.assertIs(item.effect_type, EffectType.CANCEL_TRUCO)

    def test_item_rejects_empty_or_whitespace_texts(self) -> None:
        """Verifica que `Item` rejeita `id`, `name` ou `description` vazios."""
        invalid_cases = [
            {'id': ''},
            {'id': '   '},
            {'name': ''},
            {'name': '   '},
            {'description': ''},
            {'description': '   '},
        ]
        for override in invalid_cases:
            kwargs: dict[str, object] = {
                'id': 'valid_id',
                'name': 'Nome Válido',
                'description': 'Descrição válida.',
                'source_table': 1,
                'effect_type': EffectType.REVEAL_CARD,
            }
            kwargs.update(override)
            with self.subTest(override=override), self.assertRaises(ValueError):
                Item(**kwargs)  # type: ignore[arg-type]

    def test_item_rejects_invalid_source_table_including_booleans(self) -> None:
        """Verifica rejeição de mesas inválidas e booleanos em `source_table`."""
        for bad_table in (0, 4, -1, True, False):
            with self.subTest(source_table=bad_table), self.assertRaises(ValueError):
                Item(
                    id='invalid_table',
                    name='Item Inválido',
                    description='Mesa inválida.',
                    source_table=bad_table,
                    effect_type=EffectType.SWAP_VIRA,
                )

    def test_item_rejects_unknown_effect_type(self) -> None:
        """Verifica que um tipo de efeito desconhecido dispara `ValueError`."""
        with self.assertRaises(ValueError):
            Item(
                id='unknown_effect',
                name='Efeito Desconhecido',
                description='Deve falhar na criação.',
                source_table=3,
                effect_type='invalid_effect',  # type: ignore[arg-type]
            )

    def test_item_clone_creates_independent_instance(self) -> None:
        """Verifica que `clone` cria uma cópia independente sem mutação compartilhada."""
        original = Item(
            id='xray_glasses',
            name='Óculos de Raio-X',
            description='Revela uma carta adversária.',
            source_table=1,
            effect_type=EffectType.REVEAL_CARD,
        )
        cloned = original.clone()

        self.assertIsNot(cloned, original)
        self.assertEqual(cloned, original)

        cloned.consumed = True
        self.assertFalse(original.consumed)
        self.assertTrue(original.is_available)

    def test_create_placeholder_items_returns_three_distinct_fresh_items(self) -> None:
        """Verifica os 3 itens placeholder, mesas únicas e isolamento entre chamadas."""
        first_batch = create_placeholder_items()
        second_batch = create_placeholder_items()

        self.assertEqual(len(first_batch), 3)
        self.assertEqual({item.source_table for item in first_batch}, {1, 2, 3})
        self.assertEqual(
            {item.effect_type for item in first_batch},
            {
                EffectType.REVEAL_CARD,
                EffectType.CANCEL_TRUCO,
                EffectType.SWAP_VIRA,
            },
        )
        self.assertEqual(len({item.id for item in first_batch}), 3)
        self.assertTrue(all(not item.consumed for item in first_batch))

        first_batch[0].consumed = True
        self.assertFalse(second_batch[0].consumed)

    def test_get_table_item_returns_matching_item_and_validates_table(self) -> None:
        """Verifica busca de item por mesa preliminar e validação de mesa inválida."""
        for table in (1, 2, 3):
            item_a = get_table_item(table)
            item_b = get_table_item(table)
            self.assertEqual(item_a.source_table, table)
            self.assertIsNot(item_a, item_b)

        for invalid_table in (0, 4, -2, True, False):
            with self.subTest(invalid_table=invalid_table), self.assertRaises(ValueError):
                get_table_item(invalid_table)


if __name__ == '__main__':
    unittest.main()
