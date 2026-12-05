"""Testes de contrato para estados, decisões e políticas dos bots."""

import unittest
from dataclasses import FrozenInstanceError, fields

from core.truco.bots import (
    BotActionType,
    BotDecision,
    BotPolicy,
    BotRole,
    BotState,
    PartnerSignal,
)


class _CompleteBotPolicyStub:
    """Stub completo que implementa o protocolo BotPolicy."""

    def decide(self, match_state: object, bot_state: BotState) -> BotDecision:
        """Retorna uma decisão fixa válida para testes de protocolo."""
        return BotDecision(action=BotActionType.PLAY_CARD, card_index=0)


class _IncompleteBotPolicyStub:
    """Stub incompleto sem o método decide."""


class BotContractsTestCase(unittest.TestCase):
    """Valida enums, dataclasses e protocolo dos bots e sinais."""

    def test_bot_enums_define_expected_values(self) -> None:
        """Garante os valores esperados de papel, ação e sinal do parceiro."""
        self.assertEqual(
            [role.value for role in BotRole],
            ['partner', 'opponent', 'boss'],
        )
        self.assertEqual(
            [action.value for action in BotActionType],
            [
                'play_card',
                'request_truco',
                'accept_truco',
                'fold_truco',
                'raise_truco',
            ],
        )
        self.assertEqual(
            [signal.value for signal in PartnerSignal],
            ['win_first', 'hold_weak', 'can_truco', 'have_manilha'],
        )

    def test_bot_state_is_frozen_and_has_no_drunkenness_field(self) -> None:
        """Garante imutabilidade de BotState e ausência de atributo de bebedeira."""
        bot_state = BotState(
            player_id='rival_1',
            role=BotRole.OPPONENT,
            bluff_tendency=0.4,
            is_bluffing=True,
            speech_pool=('Truco, marreco!',),
            last_speech='Truco, marreco!',
            pending_signal=None,
        )
        field_names = {item.name for item in fields(BotState)}
        self.assertNotIn('drunkenness_level', field_names)
        self.assertFalse(hasattr(bot_state, 'drunkenness_level'))

        with self.assertRaises(FrozenInstanceError):
            bot_state.is_bluffing = False  # type: ignore[misc]

    def test_bot_state_rejects_out_of_range_bluff_tendency(self) -> None:
        """Rejeita tendência de blefe fora do intervalo fechado [0.0, 1.0]."""
        with self.assertRaises(ValueError):
            BotState(player_id='rival_1', role=BotRole.OPPONENT, bluff_tendency=-0.1)

        with self.assertRaises(ValueError):
            BotState(player_id='rival_1', role=BotRole.OPPONENT, bluff_tendency=1.1)

    def test_bot_decision_is_frozen_and_validates_play_card_index(self) -> None:
        """Exige índice de carta não-negativo quando a ação é PLAY_CARD."""
        decision = BotDecision(
            action=BotActionType.PLAY_CARD,
            card_index=1,
            speech='Vamos nessa!',
            is_bluff=False,
        )
        self.assertEqual(decision.card_index, 1)
        with self.assertRaises(FrozenInstanceError):
            decision.card_index = 2  # type: ignore[misc]

        with self.assertRaises(ValueError):
            BotDecision(action=BotActionType.PLAY_CARD, card_index=None)

        with self.assertRaises(ValueError):
            BotDecision(action=BotActionType.PLAY_CARD, card_index=-1)

        # Outras ações não exigem card_index.
        truco_decision = BotDecision(action=BotActionType.REQUEST_TRUCO)
        self.assertIsNone(truco_decision.card_index)

    def test_bot_policy_protocol_is_runtime_checkable(self) -> None:
        """Garante que BotPolicy valida conformidade em tempo de execução."""
        self.assertIsInstance(_CompleteBotPolicyStub(), BotPolicy)
        self.assertNotIsInstance(_IncompleteBotPolicyStub(), BotPolicy)


if __name__ == '__main__':
    unittest.main()
