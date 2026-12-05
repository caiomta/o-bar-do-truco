"""Testes de contrato para estados da partida, rodadas, jogadores, apostas e itens."""

import unittest
from dataclasses import FrozenInstanceError

from core.truco.bots import BotRole, BotState, PartnerSignal
from core.truco.cards import Card, CardRank, CardSuit
from core.truco.states import (
    BET_LADDER,
    WINNING_SCORE,
    BetState,
    ItemEffectContext,
    ItemEffectResult,
    MatchPhase,
    MatchState,
    PlayedCard,
    PlayerState,
    RoundState,
    SeatPosition,
    TeamId,
    TeamScores,
    TrickOutcome,
    TrucoResponse,
)


class StateContractsTestCase(unittest.TestCase):
    """Valida constantes, enums, imutabilidade e invariantes de estado."""

    def test_constants_and_enums_have_expected_values(self) -> None:
        """Garante valores esperados de escada de apostas, pontuação e enums."""
        self.assertEqual(BET_LADDER, (1, 3, 6, 9, 12))
        self.assertEqual(WINNING_SCORE, 12)
        self.assertEqual([team.value for team in TeamId], ['team_a', 'team_b'])
        self.assertEqual(
            [seat.value for seat in SeatPosition],
            ['bottom', 'right', 'top', 'left'],
        )
        self.assertEqual(
            [resp.value for resp in TrucoResponse],
            ['accept', 'fold', 'raise'],
        )
        self.assertEqual(
            [outcome.value for outcome in TrickOutcome],
            ['team_a', 'team_b', 'draw'],
        )
        self.assertEqual(
            [phase.value for phase in MatchPhase],
            [
                'waiting_start',
                'playing',
                'awaiting_truco_response',
                'awaiting_hand_of_eleven',
                'hand_finished',
                'match_finished',
            ],
        )

    def test_team_scores_validation_and_immutable_updates(self) -> None:
        """Valida pontuação não-negativa e soma imutável limitada a WINNING_SCORE."""
        scores = TeamScores(team_a=3, team_b=9)
        self.assertEqual(scores.for_team(TeamId.TEAM_A), 3)
        self.assertEqual(scores.for_team(TeamId.TEAM_B), 9)

        updated = scores.with_points_added(TeamId.TEAM_B, 6)
        self.assertEqual(updated.team_b, 12)
        self.assertEqual(scores.team_b, 9)

        with self.assertRaises(FrozenInstanceError):
            scores.team_a = 5  # type: ignore[misc]

        with self.assertRaises(ValueError):
            TeamScores(team_a=-1, team_b=0)

        with self.assertRaises(ValueError):
            scores.with_points_added(TeamId.TEAM_A, -2)

    def test_bet_state_validates_ladder_and_pending_fields(self) -> None:
        """Rejeita valores fora da escada de apostas ou espera inconsistente."""
        bet = BetState(
            current_value=3,
            pending_value=6,
            requester_team=TeamId.TEAM_A,
            awaiting_response=True,
        )
        self.assertEqual(bet.current_value, 3)

        with self.assertRaises(FrozenInstanceError):
            bet.current_value = 6  # type: ignore[misc]

        with self.assertRaises(ValueError):
            BetState(current_value=2)

        with self.assertRaises(ValueError):
            BetState(current_value=1, pending_value=4)

        with self.assertRaises(ValueError):
            BetState(
                current_value=1,
                pending_value=None,
                requester_team=TeamId.TEAM_A,
                awaiting_response=True,
            )

        with self.assertRaises(ValueError):
            BetState(
                current_value=1,
                pending_value=3,
                requester_team=None,
                awaiting_response=True,
            )

    def test_player_state_validates_human_and_bot_consistency(self) -> None:
        """Impede jogador humano com bot_state e garante imutabilidade."""
        card = Card(rank=CardRank.ACE, suit=CardSuit.SPADES)
        human = PlayerState(
            player_id='barto',
            name='Bartô',
            team=TeamId.TEAM_A,
            seat=SeatPosition.BOTTOM,
            hand=(card,),
            is_human=True,
            bot_state=None,
        )
        self.assertEqual(human.hand, (card,))

        with self.assertRaises(FrozenInstanceError):
            human.name = 'Outro'  # type: ignore[misc]

        with self.assertRaises(ValueError):
            PlayerState(
                player_id='barto',
                name='Bartô',
                team=TeamId.TEAM_A,
                seat=SeatPosition.BOTTOM,
                is_human=True,
                bot_state=BotState(player_id='barto', role=BotRole.PARTNER),
            )

    def test_round_state_item_contracts_and_match_state_helpers(self) -> None:
        """Valida RoundState, contratos de item e auxiliares de MatchState."""
        card_vira = Card(rank=CardRank.FOUR, suit=CardSuit.CLUBS)
        played = PlayedCard(
            player_id='barto',
            card=Card(rank=CardRank.THREE, suit=CardSuit.HEARTS),
        )
        round_state = RoundState(
            hand_number=1,
            trick_number=1,
            vira=card_vira,
            manilha_rank=CardRank.FIVE,
            table_cards=(played,),
            last_signal=PartnerSignal.WIN_FIRST,
        )
        self.assertEqual(round_state.bet, BetState())

        players = (
            PlayerState(
                player_id='barto',
                name='Bartô',
                team=TeamId.TEAM_A,
                seat=SeatPosition.BOTTOM,
                is_human=True,
            ),
            PlayerState(
                player_id='rival_1',
                name='Zé',
                team=TeamId.TEAM_B,
                seat=SeatPosition.RIGHT,
                bot_state=BotState(player_id='rival_1', role=BotRole.OPPONENT),
            ),
            PlayerState(
                player_id='partner',
                name='Parceiro',
                team=TeamId.TEAM_A,
                seat=SeatPosition.TOP,
                bot_state=BotState(player_id='partner', role=BotRole.PARTNER),
            ),
            PlayerState(
                player_id='rival_2',
                name='Chico',
                team=TeamId.TEAM_B,
                seat=SeatPosition.LEFT,
                bot_state=BotState(player_id='rival_2', role=BotRole.OPPONENT),
            ),
        )

        match_state = MatchState(
            players=players,
            scores=TeamScores(team_a=12, team_b=6),
            current_turn_player_id='partner',
            dealer_player_id='rival_2',
            round_state=round_state,
            phase=MatchPhase.MATCH_FINISHED,
            winner_team=TeamId.TEAM_A,
        )

        self.assertEqual(match_state.human_player, players[0])
        self.assertEqual(match_state.current_player, players[2])
        self.assertEqual(match_state.get_player('rival_1'), players[1])
        self.assertTrue(match_state.is_finished)

        with self.assertRaises(ValueError):
            match_state.get_player('desconhecido')

        context = ItemEffectContext(
            player_id='barto',
            target_player_id='rival_1',
            target_card_index=0,
        )
        result = ItemEffectResult(applied=True, item_id='oculos_nerd', message='OK')
        self.assertTrue(result.applied)
        self.assertEqual(context.target_player_id, 'rival_1')
        with self.assertRaises(FrozenInstanceError):
            round_state.trick_number = 2  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            match_state.phase = MatchPhase.PLAYING  # type: ignore[misc]


if __name__ == '__main__':
    unittest.main()
