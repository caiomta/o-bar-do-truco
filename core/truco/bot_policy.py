"""Implementação padrão da política de decisão dos bots no Truco 2v2."""

from __future__ import annotations

import random

from core.truco.bots import (
    BotActionType,
    BotDecision,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import CardRank
from core.truco.rules import MANILHA_BASE_STRENGTH, get_card_strength
from core.truco.states import BET_LADDER, MatchPhase, MatchState, PlayerState


class TrucoBotPolicy:
    """Política heurística para parceiro, adversários e boss no Truco 2v2."""

    def __init__(self, rng: random.Random | None = None) -> None:
        """Inicializa a política com gerador pseudoaleatório opcional.

        Args:
            rng: Gerador opcional para decisões de blefe e escolha de falas.
        """
        self._rng = rng if rng is not None else random.Random()

    def decide(self, match_state: MatchState, bot_state: BotState) -> BotDecision:
        """Calcula a próxima ação do bot com base no estado atual da partida.

        Args:
            match_state: Snapshot atual e imutável da partida.
            bot_state: Estado próprio do bot que está tomando a decisão.

        Returns:
            `BotDecision` com a ação escolhida, índice de carta e fala opcional.
        """
        player = match_state.get_player(bot_state.player_id)
        manilha_rank = match_state.round_state.manilha_rank or CardRank.FOUR
        strengths = [get_card_strength(card, manilha_rank) for card in player.hand]

        if match_state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE:
            return self._decide_truco_response(match_state, player, bot_state, strengths)

        if self._should_request_truco(match_state, player, bot_state, strengths):
            is_bluff = not strengths or max(strengths) < 8
            return BotDecision(
                action=BotActionType.REQUEST_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=is_bluff,
            )

        card_index = self._choose_card_index(match_state, player, bot_state, strengths)
        return BotDecision(
            action=BotActionType.PLAY_CARD,
            card_index=card_index,
        )

    def _decide_truco_response(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        strengths: list[int],
    ) -> BotDecision:
        """Decide entre aceitar, subir ou correr diante de um pedido de truco."""
        bet = match_state.round_state.bet
        max_strength = max(strengths, default=0)
        avg_strength = sum(strengths) / len(strengths) if strengths else 0.0

        can_raise = (
            bet.pending_value is not None
            and bet.pending_value < BET_LADDER[-1]
            and bet.requester_team is not player.team
        )
        if can_raise and max_strength >= MANILHA_BASE_STRENGTH + 2:
            return BotDecision(
                action=BotActionType.RAISE_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=False,
            )

        if max_strength >= 8 or avg_strength >= 6.5:
            return BotDecision(
                action=BotActionType.ACCEPT_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=False,
            )

        if self._rng.random() < bot_state.bluff_tendency * 0.5:
            return BotDecision(
                action=BotActionType.ACCEPT_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=True,
            )

        return BotDecision(action=BotActionType.FOLD_TRUCO)

    def _should_request_truco(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        strengths: list[int],
    ) -> bool:
        """Avalia se o bot deve pedir aumento de aposta antes de jogar uma carta."""
        round_state = match_state.round_state
        if (
            match_state.phase is not MatchPhase.PLAYING
            or round_state.is_hand_of_eleven
            or round_state.is_iron_hand
        ):
            return False

        bet = round_state.bet
        if bet.requester_team is player.team or bet.current_value >= BET_LADDER[-1]:
            return False

        if bot_state.role is BotRole.PARTNER and bot_state.pending_signal in (
            PartnerSignal.CAN_TRUCO,
            PartnerSignal.HAVE_MANILHA,
        ):
            return True

        max_strength = max(strengths, default=0)
        strong_cards = sum(1 for value in strengths if value >= 8)
        if max_strength >= MANILHA_BASE_STRENGTH or strong_cards >= 2:
            return True

        bluff_chance = bot_state.bluff_tendency * (0.45 if bot_state.role is BotRole.BOSS else 0.3)
        return self._rng.random() < bluff_chance

    def _choose_card_index(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        strengths: list[int],
    ) -> int:
        """Escolhe o índice da carta mais adequada para a vaza atual."""
        if len(strengths) <= 1:
            return 0

        round_state = match_state.round_state
        strongest_idx = max(range(len(strengths)), key=lambda idx: strengths[idx])
        weakest_idx = min(range(len(strengths)), key=lambda idx: strengths[idx])

        if bot_state.role is BotRole.PARTNER:
            if (
                bot_state.pending_signal is PartnerSignal.WIN_FIRST
                and round_state.trick_number == 1
            ):
                return strongest_idx
            if bot_state.pending_signal is PartnerSignal.HOLD_WEAK:
                return weakest_idx

        if not round_state.table_cards:
            return strongest_idx if round_state.trick_number != 2 else weakest_idx

        manilha_rank = round_state.manilha_rank or CardRank.FOUR
        table_scores = [
            (
                match_state.get_player(played.player_id).team,
                get_card_strength(played.card, manilha_rank),
            )
            for played in round_state.table_cards
        ]
        max_table_strength = max(score for _, score in table_scores)
        winning_teams = {team for team, score in table_scores if score == max_table_strength}
        if winning_teams == {player.team}:
            return weakest_idx

        beating_indices = [
            idx for idx, value in enumerate(strengths) if value > max_table_strength
        ]
        if beating_indices:
            return min(beating_indices, key=lambda idx: strengths[idx])
        return weakest_idx

    def _pick_speech(self, bot_state: BotState) -> str | None:
        """Seleciona uma fala aleatória do pool do bot, se disponível."""
        if not bot_state.speech_pool:
            return None
        return self._rng.choice(bot_state.speech_pool)
