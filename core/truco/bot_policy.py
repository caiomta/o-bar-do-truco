"""Implementação padrão da política de decisão dos bots no Truco 2v2."""

from __future__ import annotations

import random

from core.truco.bots import (
    BET_SIGNALS,
    BotActionType,
    BotDecision,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import CardRank
from core.truco.rules import MANILHA_BASE_STRENGTH, get_card_strength
from core.truco.states import (
    BET_LADDER,
    MatchPhase,
    MatchState,
    PlayerState,
    TeamId,
    TrickOutcome,
)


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

        if match_state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
            accept = self.decide_hand_of_eleven(match_state, bot_state)
            action = BotActionType.ACCEPT_TRUCO if accept else BotActionType.FOLD_TRUCO
            return BotDecision(
                action=action,
                speech=self._pick_hand_of_eleven_speech(bot_state, accept),
                is_bluff=False,
            )

        if match_state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE:
            return self._decide_truco_response(match_state, player, bot_state, strengths)

        if self._should_request_truco(match_state, player, bot_state, strengths):
            triggered_by_signal = (
                bot_state.role is BotRole.PARTNER and bot_state.pending_signal in BET_SIGNALS
            )
            is_bluff = False if triggered_by_signal else (not strengths or max(strengths) < 8)
            speech = (
                self._pick_partner_signal_speech(bot_state, BotActionType.REQUEST_TRUCO)
                if triggered_by_signal
                else self._pick_speech(bot_state)
            )
            return BotDecision(
                action=BotActionType.REQUEST_TRUCO,
                speech=speech,
                is_bluff=is_bluff,
            )

        card_index = self._choose_card_index(match_state, player, bot_state, strengths)
        return BotDecision(
            action=BotActionType.PLAY_CARD,
            card_index=card_index,
            speech=self._pick_partner_play_speech(
                match_state, player, bot_state, card_index, strengths
            ),
        )

    def decide_hand_of_eleven(self, match_state: MatchState, bot_state: BotState) -> bool:
        """Avalia se o bot deve aceitar jogar a Mão de 11 valendo 3 pontos.

        Args:
            match_state: Snapshot atual e imutável da partida.
            bot_state: Estado próprio do bot consultado.

        Returns:
            ``True`` para jogar valendo 3 pontos; ``False`` para correr cedendo 1.
        """
        player = match_state.get_player(bot_state.player_id)
        manilha_rank = match_state.round_state.manilha_rank or CardRank.FOUR

        if bot_state.role is BotRole.PARTNER:
            if bot_state.pending_signal in BET_SIGNALS:
                return True

            team_strengths = [
                get_card_strength(card, manilha_rank)
                for teammate in match_state.players
                if teammate.team is player.team
                for card in teammate.hand
            ]
            if not team_strengths:
                return False

            has_manilha = max(team_strengths) >= MANILHA_BASE_STRENGTH
            strong_cards = sum(1 for value in team_strengths if value >= 8)
            avg_strength = sum(team_strengths) / len(team_strengths)
            return (
                has_manilha
                or strong_cards >= 2
                or (avg_strength >= 6.5 and max(team_strengths) >= 7)
            )

        own_strengths = [get_card_strength(card, manilha_rank) for card in player.hand]
        if not own_strengths:
            return False
        has_manilha = max(own_strengths) >= MANILHA_BASE_STRENGTH
        strong_cards = sum(1 for value in own_strengths if value >= 8)
        avg_strength = sum(own_strengths) / len(own_strengths)
        return has_manilha or strong_cards >= 2 or avg_strength >= 6.5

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
        if bot_state.role is BotRole.PARTNER:
            if bot_state.pending_signal is PartnerSignal.CAN_TRUCO:
                action = BotActionType.RAISE_TRUCO if can_raise else BotActionType.ACCEPT_TRUCO
                return BotDecision(
                    action=action,
                    speech=self._pick_partner_signal_speech(bot_state, action),
                    is_bluff=False,
                )
            if bot_state.pending_signal is PartnerSignal.HAVE_MANILHA:
                action = (
                    BotActionType.RAISE_TRUCO
                    if can_raise and max_strength >= 8
                    else BotActionType.ACCEPT_TRUCO
                )
                return BotDecision(
                    action=action,
                    speech=self._pick_partner_signal_speech(bot_state, action),
                    is_bluff=False,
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

        if bot_state.role is BotRole.PARTNER and bot_state.pending_signal in BET_SIGNALS:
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
        team_outcome = TrickOutcome.TEAM_A if player.team is TeamId.TEAM_A else TrickOutcome.TEAM_B
        table_lead = self._get_table_lead(match_state)

        if table_lead is not None and table_lead[1] == {player.team}:
            return weakest_idx

        if bot_state.role is BotRole.PARTNER:
            if bot_state.pending_signal is PartnerSignal.HOLD_WEAK:
                return weakest_idx
            is_tiebreaker = TrickOutcome.DRAW in round_state.trick_winners
            if bot_state.pending_signal is PartnerSignal.WIN_FIRST and (
                round_state.trick_number == 1 or is_tiebreaker
            ):
                return strongest_idx

        if table_lead is None:
            if (
                round_state.trick_number == 2
                and round_state.trick_winners
                and round_state.trick_winners[0] is team_outcome
            ):
                return weakest_idx
            return strongest_idx

        max_table_strength = table_lead[0]
        beating_indices = [idx for idx, value in enumerate(strengths) if value > max_table_strength]
        if beating_indices:
            return min(beating_indices, key=lambda idx: strengths[idx])

        if (
            bot_state.role is BotRole.PARTNER
            and round_state.trick_winners
            and round_state.trick_winners[0] is team_outcome
        ):
            tying_indices = [
                idx for idx, value in enumerate(strengths) if value == max_table_strength
            ]
            if tying_indices:
                return tying_indices[0]

        return weakest_idx

    def _get_table_lead(self, match_state: MatchState) -> tuple[int, set[TeamId]] | None:
        """Retorna a maior força da mesa e as duplas empatadas nela, se houver cartas."""
        round_state = match_state.round_state
        if not round_state.table_cards:
            return None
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
        return (max_table_strength, winning_teams)

    def _is_team_winning_table(self, match_state: MatchState, player: PlayerState) -> bool:
        """Indica se a dupla do jogador já lidera isoladamente a vaza atual."""
        table_lead = self._get_table_lead(match_state)
        return table_lead is not None and table_lead[1] == {player.team}

    def _pick_partner_play_speech(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        card_index: int,
        strengths: list[int],
    ) -> str | None:
        """Seleciona fala contextual curta para jogada de carta do parceiro."""
        if bot_state.role is not BotRole.PARTNER:
            return None
        if self._is_team_winning_table(match_state, player):
            return 'Essa já é nossa, vou de leve!'
        if bot_state.pending_signal is PartnerSignal.HOLD_WEAK:
            return 'Jogando baixo, é contigo!'
        round_state = match_state.round_state
        is_tiebreaker = TrickOutcome.DRAW in round_state.trick_winners
        if bot_state.pending_signal is PartnerSignal.WIN_FIRST and (
            round_state.trick_number == 1 or is_tiebreaker
        ):
            return 'Vou garantir essa!'
        if 0 <= card_index < len(strengths) and strengths[card_index] >= MANILHA_BASE_STRENGTH:
            return 'Toma manilha na mesa!'
        return None

    def _pick_partner_signal_speech(
        self,
        bot_state: BotState,
        action: BotActionType,
    ) -> str | None:
        """Seleciona fala de reação do parceiro ao apostar com base em sinal."""
        if action is BotActionType.REQUEST_TRUCO:
            if bot_state.pending_signal is PartnerSignal.CAN_TRUCO:
                return 'É agora, TRUCO!'
            if bot_state.pending_signal is PartnerSignal.HAVE_MANILHA:
                return 'Com a tua manilha eu truco!'
        if action is BotActionType.RAISE_TRUCO:
            return 'Pode subir que a gente banca!'
        if action is BotActionType.ACCEPT_TRUCO:
            return 'Tamo dentro, aceito!'
        return self._pick_speech(bot_state)

    def _pick_hand_of_eleven_speech(self, bot_state: BotState, accept: bool) -> str | None:
        """Seleciona fala do bot ao decidir jogar ou correr na Mão de 11."""
        if bot_state.role is BotRole.PARTNER:
            return (
                'Mão boa, vamos jogar essa de 11!'
                if accept
                else 'Mão fraca, melhor correr dessa de 11.'
            )
        return self._pick_speech(bot_state)

    def _pick_speech(self, bot_state: BotState) -> str | None:
        """Seleciona uma fala aleatória do pool do bot, se disponível."""
        if not bot_state.speech_pool:
            return None
        return self._rng.choice(bot_state.speech_pool)
