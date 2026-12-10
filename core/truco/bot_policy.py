"""Implementação padrão da política de decisão dos bots no Truco 2v2."""

from __future__ import annotations

import random

from core.truco.bots import (
    BET_SIGNALS,
    BotActionType,
    BotArchetype,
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

# Tiques observáveis exibidos conforme o arquétipo e o estado emocional do bot
_AGGRESSIVE_BLUFF_TELLS: tuple[str, ...] = (
    'Bate a mão na mesa desafiando o olhar.',
    'Inclina o corpo para frente com um sorriso provocado.',
    'Estala os dedos antes mesmo de olhar todas as cartas.',
)

_CALCULATING_NERVOUS_TELLS: tuple[str, ...] = (
    'Coça a sobrancelha rapidamente evitando contato visual.',
    'Ajeita as cartas na mão repetidas vezes.',
    'Engole em seco olhando de soslaio para a vira.',
)

_CHAOTIC_DRUNK_TELLS: tuple[str, ...] = (
    'Soluça e quase deixa a carta virar para cima.',
    'Dá uma golada e ri sozinho sem motivo aparente.',
    'Pisca os dois olhos achando que mandou sinal.',
)

_BOSS_PRESSURE_TELLS: tuple[str, ...] = (
    'Ajusta o monóculo com um sorriso frio.',
    'Gira uma ficha dourada entre os dedos.',
    'Bate a casca na mesa medindo sua reação.',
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
            `BotDecision` com a ação escolhida, índice de carta, fala e tique.
        """
        archetype = self._resolve_archetype(bot_state)

        # Mão de 11 tem prioridade sobre qualquer jogada ou pedido de truco
        if match_state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
            accept = self.decide_hand_of_eleven(match_state, bot_state)
            action = (
                BotActionType.ACCEPT_HAND_OF_ELEVEN if accept else BotActionType.FOLD_HAND_OF_ELEVEN
            )
            return BotDecision(
                action=action,
                speech=self._pick_hand_of_eleven_speech(bot_state, accept),
                is_bluff=False,
                tell=self._pick_tell(
                    archetype,
                    is_bluff=False,
                    pressured=True,
                    bot_state=bot_state,
                ),
            )

        player = match_state.get_player(bot_state.player_id)
        manilha_rank = match_state.round_state.manilha_rank or CardRank.FOUR
        strengths = [get_card_strength(card, manilha_rank) for card in player.hand]

        # Avalia resposta antes de jogar carta quando há truco pendente na mesa
        if match_state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE:
            return self._decide_truco_response(match_state, player, bot_state, strengths)

        # Verifica se vale pedir aumento antes de descer carta na vaza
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
                tell=self._pick_tell(
                    archetype,
                    is_bluff=is_bluff,
                    pressured=False,
                    bot_state=bot_state,
                ),
            )

        # Escolhe a carta e define se a jogada vai acompanhada de blefe ou tique
        card_index = self._choose_card_index(match_state, player, bot_state, strengths)
        partner_speech = self._pick_partner_play_speech(
            match_state, player, bot_state, card_index, strengths
        )
        is_bluff = (
            False
            if bot_state.role is BotRole.PARTNER
            else self._should_bluff_on_play(archetype, bot_state, strengths)
        )
        speech = (
            partner_speech
            if partner_speech is not None
            else (
                self._pick_speech(bot_state)
                if (is_bluff or bot_state.drunk_level >= 0.65)
                else None
            )
        )
        return BotDecision(
            action=BotActionType.PLAY_CARD,
            card_index=card_index,
            speech=speech,
            is_bluff=is_bluff,
            tell=self._pick_tell(
                archetype,
                is_bluff=is_bluff,
                pressured=False,
                bot_state=bot_state,
            ),
        )

    def decide_hand_of_eleven(self, match_state: MatchState, bot_state: BotState) -> bool:
        """Decide se a dupla do bot aceita jogar a Mão de 11 ou corre.

        Args:
            match_state: Snapshot atual da partida na fase ``AWAITING_HAND_OF_ELEVEN``.
            bot_state: Estado próprio do bot que está tomando a decisão.

        Returns:
            ``True`` para jogar valendo 3 pontos; ``False`` para correr cedendo 1.
        """
        player = match_state.get_player(bot_state.player_id)
        manilha_rank = match_state.round_state.manilha_rank or CardRank.FOUR

        # Parceiro coopera avaliando sinais táticos e a força combinada da dupla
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

        strengths = [get_card_strength(card, manilha_rank) for card in player.hand]
        max_strength = max(strengths, default=0)
        strong_cards = sum(1 for value in strengths if value >= 8)
        archetype = self._resolve_archetype(bot_state)

        # Boss considera a força combinada da dupla antes de aceitar os 3 pontos
        if archetype is BotArchetype.BOSS:
            team_strengths = [
                get_card_strength(card, manilha_rank)
                for member in match_state.players
                if member.team is player.team
                for card in member.hand
            ]
            team_max = max(team_strengths, default=0)
            team_strong = sum(1 for value in team_strengths if value >= 8)
            return team_max >= MANILHA_BASE_STRENGTH or team_strong >= 2

        # Agressivo tende a aceitar a Mão de 11 mesmo com cartas intermediárias
        if archetype is BotArchetype.AGGRESSIVE:
            return max_strength >= 7 or self._rng.random() < 0.65

        # Caótico decide com base no nível de embriaguez, assumindo mais risco
        if archetype is BotArchetype.CHAOTIC:
            chaos = max(0.35, bot_state.drunk_level)
            return max_strength >= 8 or self._rng.random() < (0.40 + 0.45 * chaos)

        # Calculista só aceita com manilha ou pelo menos duas cartas fortes
        return max_strength >= MANILHA_BASE_STRENGTH or strong_cards >= 2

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
        archetype = self._resolve_archetype(bot_state)

        # Verifica se ainda é possível subir a aposta dentro do teto da partida
        can_raise = (
            bet.pending_value is not None
            and bet.pending_value < BET_LADDER[-1]
            and bet.requester_team is not player.team
        )
        # Parceiro responde imediatamente a sinais táticos de aposta
        if bot_state.role is BotRole.PARTNER:
            if bot_state.pending_signal is PartnerSignal.CAN_TRUCO:
                action = BotActionType.RAISE_TRUCO if can_raise else BotActionType.ACCEPT_TRUCO
                return BotDecision(
                    action=action,
                    speech=self._pick_partner_signal_speech(bot_state, action),
                    is_bluff=False,
                    tell=self._pick_tell(
                        archetype, is_bluff=False, pressured=True, bot_state=bot_state
                    ),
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
                    tell=self._pick_tell(
                        archetype, is_bluff=False, pressured=True, bot_state=bot_state
                    ),
                )

        # Agressivo pressiona subindo a aposta ou pagando mesmo com cartas medianas
        if archetype is BotArchetype.AGGRESSIVE:
            if can_raise and (
                max_strength >= MANILHA_BASE_STRENGTH
                or self._rng.random() < (0.30 + 0.35 * bot_state.bluff_tendency)
            ):
                is_bluff = max_strength < 8
                return BotDecision(
                    action=BotActionType.RAISE_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=is_bluff,
                    tell=self._pick_tell(archetype, is_bluff, pressured=True, bot_state=bot_state),
                )
            if max_strength >= 5 or self._rng.random() < 0.65:
                is_bluff = max_strength < 6
                return BotDecision(
                    action=BotActionType.ACCEPT_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=is_bluff,
                    tell=self._pick_tell(archetype, is_bluff, pressured=True, bot_state=bot_state),
                )
            return BotDecision(
                action=BotActionType.FOLD_TRUCO,
                tell=self._pick_tell(
                    archetype, is_bluff=False, pressured=True, bot_state=bot_state
                ),
            )

        # Caótico reage de forma imprevisível conforme o nível de embriaguez
        if archetype is BotArchetype.CHAOTIC:
            chaos = max(0.35, bot_state.drunk_level)
            roll = self._rng.random()
            if can_raise and roll < 0.35 * chaos:
                is_bluff = max_strength < 8
                return BotDecision(
                    action=BotActionType.RAISE_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=is_bluff,
                    tell=self._pick_tell(archetype, is_bluff, pressured=True, bot_state=bot_state),
                )
            if roll < 0.35 * chaos + 0.45:
                is_bluff = max_strength < 7
                return BotDecision(
                    action=BotActionType.ACCEPT_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=is_bluff,
                    tell=self._pick_tell(archetype, is_bluff, pressured=True, bot_state=bot_state),
                )
            return BotDecision(
                action=BotActionType.FOLD_TRUCO,
                tell=self._pick_tell(
                    archetype, is_bluff=False, pressured=True, bot_state=bot_state
                ),
            )

        # Boss sobe com manilha alta ou blefa seletivamente mantendo pressão
        if archetype is BotArchetype.BOSS:
            if can_raise and (
                max_strength >= MANILHA_BASE_STRENGTH + 1
                or (max_strength >= 8 and self._rng.random() < bot_state.bluff_tendency * 0.45)
            ):
                is_bluff = max_strength < MANILHA_BASE_STRENGTH
                return BotDecision(
                    action=BotActionType.RAISE_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=is_bluff,
                    tell=self._pick_tell(archetype, is_bluff, pressured=True, bot_state=bot_state),
                )
            if max_strength >= 7 or avg_strength >= 6.0:
                return BotDecision(
                    action=BotActionType.ACCEPT_TRUCO,
                    speech=self._pick_speech(bot_state),
                    is_bluff=False,
                    tell=self._pick_tell(
                        archetype,
                        is_bluff=False,
                        pressured=True,
                        bot_state=bot_state,
                    ),
                )
            return BotDecision(
                action=BotActionType.FOLD_TRUCO,
                tell=self._pick_tell(
                    archetype, is_bluff=False, pressured=True, bot_state=bot_state
                ),
            )

        # Calculista segue a heurística conservadora padrão de força da mão
        if can_raise and max_strength >= MANILHA_BASE_STRENGTH + 2:
            return BotDecision(
                action=BotActionType.RAISE_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=False,
                tell=self._pick_tell(
                    archetype, is_bluff=False, pressured=True, bot_state=bot_state
                ),
            )

        if max_strength >= 8 or avg_strength >= 6.5:
            return BotDecision(
                action=BotActionType.ACCEPT_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=False,
                tell=self._pick_tell(
                    archetype, is_bluff=False, pressured=True, bot_state=bot_state
                ),
            )

        if self._rng.random() < bot_state.bluff_tendency * 0.5:
            return BotDecision(
                action=BotActionType.ACCEPT_TRUCO,
                speech=self._pick_speech(bot_state),
                is_bluff=True,
                tell=self._pick_tell(archetype, is_bluff=True, pressured=True, bot_state=bot_state),
            )

        return BotDecision(
            action=BotActionType.FOLD_TRUCO,
            tell=self._pick_tell(archetype, is_bluff=False, pressured=True, bot_state=bot_state),
        )

    def _should_request_truco(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        strengths: list[int],
    ) -> bool:
        """Avalia se o bot deve pedir aumento de aposta antes de jogar uma carta."""
        round_state = match_state.round_state

        # Bloqueia pedidos fora da fase ativa ou em Mão de 11 / Mão de Ferro
        if (
            match_state.phase is not MatchPhase.PLAYING
            or round_state.is_hand_of_eleven
            or round_state.is_iron_hand
        ):
            return False

        # Impede pedido consecutivo da mesma dupla ou acima do teto (12 pontos)
        bet = round_state.bet
        if bet.requester_team is player.team or bet.current_value >= BET_LADDER[-1]:
            return False

        # Parceiro obedece imediatamente ao sinal tático enviado pelo jogador
        if bot_state.role is BotRole.PARTNER and bot_state.pending_signal in BET_SIGNALS:
            return True

        archetype = self._resolve_archetype(bot_state)
        max_strength = max(strengths, default=0)
        strong_cards = sum(1 for value in strengths if value >= 8)

        # Agressivo força truco logo na primeira vaza ou com cartas intermediárias
        if archetype is BotArchetype.AGGRESSIVE:
            if round_state.trick_number == 1:
                prob = min(0.95, 0.60 + 0.25 * bot_state.bluff_tendency)
                return self._rng.random() < prob
            return max_strength >= 8 or self._rng.random() < (
                0.30 + 0.40 * bot_state.bluff_tendency
            )

        # Caótico pede aumento de forma errática conforme o nível de embriaguez
        if archetype is BotArchetype.CHAOTIC:
            chaos = max(0.35, bot_state.drunk_level)
            return self._rng.random() < (0.20 + 0.45 * chaos)

        # Garante pedido com manilha ou par de cartas fortes em qualquer perfil
        if max_strength >= MANILHA_BASE_STRENGTH or strong_cards >= 2:
            return True

        # Boss aproveita vantagem parcial quando venceu ou empatou a primeira vaza
        own_outcome = TrickOutcome.TEAM_A if player.team is TeamId.TEAM_A else TrickOutcome.TEAM_B
        if (
            archetype is BotArchetype.BOSS
            and round_state.trick_winners
            and round_state.trick_winners[0] in (own_outcome, TrickOutcome.DRAW)
            and max_strength >= 7
        ):
            return True

        bluff_chance = bot_state.bluff_tendency * (0.45 if archetype is BotArchetype.BOSS else 0.3)
        return self._rng.random() < bluff_chance

    def _choose_card_index(
        self,
        match_state: MatchState,
        player: PlayerState,
        bot_state: BotState,
        strengths: list[int],
    ) -> int:
        """Escolhe o índice da carta mais adequada para a vaza atual."""
        # Se restar apenas uma carta na mão, não há escolha a fazer
        if len(strengths) <= 1:
            return 0

        round_state = match_state.round_state
        archetype = self._resolve_archetype(bot_state)
        strongest_idx = max(range(len(strengths)), key=lambda idx: strengths[idx])
        weakest_idx = min(range(len(strengths)), key=lambda idx: strengths[idx])
        team_outcome = TrickOutcome.TEAM_A if player.team is TeamId.TEAM_A else TrickOutcome.TEAM_B
        table_lead = self._get_table_lead(match_state)

        if table_lead is not None and table_lead[1] == {player.team}:
            return weakest_idx

        # Respeita a sinalização tática do jogador humano para o parceiro
        if bot_state.role is BotRole.PARTNER:
            if bot_state.pending_signal is PartnerSignal.HOLD_WEAK:
                return weakest_idx
            is_tiebreaker = TrickOutcome.DRAW in round_state.trick_winners
            if bot_state.pending_signal is PartnerSignal.WIN_FIRST and (
                round_state.trick_number == 1 or is_tiebreaker
            ):
                return strongest_idx

        # Caótico pode descartar aleatoriamente conforme o nível de embriaguez (exceto parceiro)
        if bot_state.role is not BotRole.PARTNER and archetype is BotArchetype.CHAOTIC:
            chaos = max(0.35, bot_state.drunk_level)
            if self._rng.random() < chaos:
                return self._rng.randrange(len(strengths))

        # Quando abre a vaza, ajusta a escolha da carta inicial pelo arquétipo e vantagem prévia
        if table_lead is None:
            if archetype is BotArchetype.AGGRESSIVE:
                return strongest_idx
            if archetype is BotArchetype.BOSS and round_state.trick_number == 1:
                non_manilhas = [
                    idx for idx, value in enumerate(strengths) if value < MANILHA_BASE_STRENGTH
                ]
                if non_manilhas:
                    return max(non_manilhas, key=lambda idx: strengths[idx])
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

        # Na 2ª/3ª vaza após vencer a 1ª, o parceiro tenta empatar quando não consegue cobrir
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

    def _resolve_archetype(self, bot_state: BotState) -> BotArchetype:
        """Retorna o arquétipo efetivo do bot."""
        # Usa o arquétipo explícito ou infere pelo papel (Boss vs Calculista)
        if bot_state.archetype is not None:
            return bot_state.archetype
        if bot_state.role is BotRole.BOSS:
            return BotArchetype.BOSS
        return BotArchetype.CALCULATING

    def _should_bluff_on_play(
        self,
        archetype: BotArchetype,
        bot_state: BotState,
        strengths: list[int],
    ) -> bool:
        """Define se o bot simula força ou fraqueza ao jogar uma carta."""
        # Caótico blefa por efeito da bebida; demais perfis evitam blefar com manilha
        if archetype is BotArchetype.CHAOTIC:
            return bot_state.drunk_level >= 0.5 and self._rng.random() < 0.45
        if max(strengths, default=0) >= MANILHA_BASE_STRENGTH:
            return False
        return self._rng.random() < (bot_state.bluff_tendency * 0.30)

    def _pick_tell(
        self,
        archetype: BotArchetype,
        is_bluff: bool,
        pressured: bool,
        bot_state: BotState,
    ) -> str | None:
        """Seleciona o tique visível emitido pelo bot conforme arquétipo e contexto."""
        # Cada arquétipo entrega pistas distintas sob blefe, pressão ou embriaguez
        if archetype is BotArchetype.CALCULATING:
            if is_bluff or pressured:
                return self._rng.choice(_CALCULATING_NERVOUS_TELLS)
            return None

        if archetype is BotArchetype.CHAOTIC:
            if bot_state.drunk_level >= 0.35 or is_bluff:
                return self._rng.choice(_CHAOTIC_DRUNK_TELLS)
            return None

        if archetype is BotArchetype.AGGRESSIVE:
            if is_bluff or pressured:
                return self._rng.choice(_AGGRESSIVE_BLUFF_TELLS)
            return None

        if archetype is BotArchetype.BOSS:
            if is_bluff or pressured:
                return self._rng.choice(_BOSS_PRESSURE_TELLS)
            return None

        return None
