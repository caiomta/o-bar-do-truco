"""Motor real do Truco Paulista 2v2 aderente ao protocolo ``TrucoEngine``."""

from dataclasses import replace

from core.inventory import EffectContext, EffectResult
from core.truco.betting import BetManager
from core.truco.bot_policy import TrucoBotPolicy
from core.truco.bots import (
    BET_SIGNALS,
    CARD_SIGNALS,
    PARTNER_SIGNAL_ACK_SPEECHES,
    BotActionType,
    BotDecision,
    BotPolicy,
    BotRole,
    PartnerSignal,
)
from core.truco.cards import Card, CardRank, Deck
from core.truco.deck import PaulistaDeck
from core.truco.rules import (
    get_manilha_rank,
    resolve_hand_winner,
    resolve_trick_winner,
)
from core.truco.states import (
    WINNING_SCORE,
    ItemEffectContext,
    ItemEffectResult,
    MatchPhase,
    MatchState,
    PlayedCard,
    PlayerState,
    RoundState,
    TeamId,
    TeamScores,
    TrucoResponse,
)
from data.items import EffectType
from data.tables import build_table_players

_REVEAL_ITEM_IDS: frozenset[str] = frozenset({'xray_glasses', 'reveal_card'})
_CANCEL_TRUCO_ITEM_IDS: frozenset[str] = frozenset({'house_cachaca', 'cancel_truco'})
_SWAP_VIRA_ITEM_IDS: frozenset[str] = frozenset({'marked_deck', 'swap_vira'})

_ACTIVE_HAND_PHASES: frozenset[MatchPhase] = frozenset(
    {
        MatchPhase.PLAYING,
        MatchPhase.AWAITING_TRUCO_RESPONSE,
        MatchPhase.AWAITING_HAND_OF_ELEVEN,
    }
)


class _UnsetTell:
    """Sentinela interno para diferenciar ausência de ``tell`` de ``None``."""


_UNSET_TELL = _UnsetTell()


def _build_default_players() -> tuple[PlayerState, ...]:
    """Cria os quatro jogadores padrão da mesa 2v2 a partir de `data.tables`."""
    return build_table_players('mesa_1')


def _validate_players(players: tuple[PlayerState, ...]) -> None:
    """Valida que a mesa possui exatamente 4 jogadores distribuídos em 2 duplas."""
    if len(players) != 4:
        raise ValueError(f'Truco 2v2 requires exactly 4 players; got {len(players)}.')
    player_ids = {player.player_id for player in players}
    if len(player_ids) != 4:
        raise ValueError('All players at the table must have unique player_id values.')
    team_a_count = sum(1 for player in players if player.team is TeamId.TEAM_A)
    team_b_count = sum(1 for player in players if player.team is TeamId.TEAM_B)
    if team_a_count != 2 or team_b_count != 2:
        raise ValueError('Truco 2v2 requires exactly 2 players in TEAM_A and 2 in TEAM_B.')


class PaulistaTrucoEngine:
    """Implementação oficial do motor de Truco Paulista 2v2 para ``TrucoEngine``."""

    def __init__(
        self,
        deck: Deck | None = None,
        players: tuple[PlayerState, ...] | None = None,
        initial_scores: TeamScores | None = None,
        auto_start: bool = True,
        bot_policy: BotPolicy | None = None,
    ) -> None:
        """Inicializa o motor de Truco Paulista 2v2.

        Args:
            deck: Provedor de baralho conforme protocolo ``Deck``.
            players: Tupla opcional dos 4 jogadores sentados à mesa.
            initial_scores: Placar inicial opcional das duplas.
            auto_start: Se ``True``, inicia automaticamente a primeira mão
                quando a partida ainda não estiver encerrada.
            bot_policy: Política opcional de IA utilizada pelos bots da mesa.
        """
        self._deck: Deck = deck if deck is not None else PaulistaDeck()
        self._deck_pops_from_end: bool = True
        table_players = players if players is not None else _build_default_players()
        _validate_players(table_players)

        self._bet_manager = BetManager()
        self._bot_policy: BotPolicy = bot_policy if bot_policy is not None else TrucoBotPolicy()
        scores = initial_scores if initial_scores is not None else TeamScores()

        winner_team: TeamId | None = None
        phase = MatchPhase.WAITING_START
        if scores.team_a >= WINNING_SCORE:
            winner_team = TeamId.TEAM_A
            phase = MatchPhase.MATCH_FINISHED
        elif scores.team_b >= WINNING_SCORE:
            winner_team = TeamId.TEAM_B
            phase = MatchPhase.MATCH_FINISHED

        self._state = MatchState(
            players=table_players,
            scores=scores,
            current_turn_player_id=table_players[0].player_id,
            dealer_player_id=table_players[-1].player_id,
            round_state=RoundState(),
            phase=phase,
            winner_team=winner_team,
        )
        if auto_start and not self._state.is_finished:
            self.start_hand()

    def get_state(self) -> MatchState:
        """Retorna o snapshot atual e imutável da partida.

        Returns:
            Instância de ``MatchState`` consumida por UI e bots.
        """
        return self._state

    def start_hand(self) -> MatchState:
        """Inicia uma nova mão distribuindo cartas, vira e verificando mão de 11.

        Returns:
            Estado atualizado da partida após preparar a mão.

        Raises:
            ValueError: Se a partida já estiver encerrada.
        """
        if self._state.is_finished:
            raise ValueError('Cannot start a new hand after match has finished.')

        self._deck.reset()
        self._deck.shuffle()
        hands = self.deal_cards()
        vira, manilha_rank = self.draw_vira()
        bet = self._bet_manager.reset()

        # Limpa sinais pendentes, falas e tiques da mão anterior nos estados dos bots
        updated_players = tuple(
            replace(
                player,
                hand=hands[idx],
                bot_state=(
                    replace(
                        player.bot_state,
                        pending_signal=None,
                        last_speech=None,
                        is_bluffing=False,
                        tell=None,
                    )
                    if player.bot_state is not None
                    else None
                ),
            )
            for idx, player in enumerate(self._state.players)
        )

        dealer_index = self._player_index(self._state.dealer_player_id)
        first_player = updated_players[(dealer_index + 1) % len(updated_players)]

        team_a_at_eleven = self._state.scores.team_a == WINNING_SCORE - 1
        team_b_at_eleven = self._state.scores.team_b == WINNING_SCORE - 1
        is_iron_hand = team_a_at_eleven and team_b_at_eleven
        is_hand_of_eleven = team_a_at_eleven != team_b_at_eleven
        phase = MatchPhase.AWAITING_HAND_OF_ELEVEN if is_hand_of_eleven else MatchPhase.PLAYING

        next_hand_number = self._state.round_state.hand_number + 1
        self._state = replace(
            self._state,
            players=updated_players,
            current_turn_player_id=first_player.player_id,
            round_state=RoundState(
                hand_number=next_hand_number,
                trick_number=1,
                vira=vira,
                manilha_rank=manilha_rank,
                bet=bet,
                is_hand_of_eleven=is_hand_of_eleven,
                is_iron_hand=is_iron_hand,
            ),
            phase=phase,
        )
        return self._state

    def deal_cards(self) -> tuple[tuple[Card, ...], ...]:
        """Distribui três cartas para cada um dos quatro jogadores da mesa.

        Returns:
            Tupla com as quatro mãos distribuídas.
        """
        return self._deck.deal(player_count=4, cards_per_player=3)

    def draw_vira(self) -> tuple[Card, CardRank]:
        """Sorteia a carta vira e calcula o rank circular da manilha da mão.

        Returns:
            Par ``(vira, manilha_rank)`` definido para a mão atual.
        """
        vira = self._deck.draw_vira()
        return (vira, get_manilha_rank(vira))

    def play_card(self, player_id: str, card_index: int) -> MatchState:
        """Move uma carta da mão do jogador para a mesa e avança o turno.

        Quando o quarto jogador coloca sua carta na mesa, a vaza é resolvida
        automaticamente via ``resolve_trick()``.

        Args:
            player_id: Identificador do jogador da vez.
            card_index: Índice válido da carta na mão do jogador.

        Returns:
            Estado atualizado da partida após a jogada (ou resolução da vaza).

        Raises:
            ValueError: Se a fase não permitir jogada, se não for o turno do
                jogador ou se o índice da carta for inválido.
        """
        if self._state.phase is not MatchPhase.PLAYING:
            raise ValueError(f'Cannot play card during phase {self._state.phase}.')
        if player_id != self._state.current_turn_player_id:
            raise ValueError(
                f'Expected turn for {self._state.current_turn_player_id}, got {player_id}.'
            )

        player = self._state.get_player(player_id)
        if card_index < 0 or card_index >= len(player.hand):
            raise ValueError(f'Invalid card_index {card_index} for player {player_id}.')

        played_card = player.hand[card_index]
        new_hand = player.hand[:card_index] + player.hand[card_index + 1 :]
        updated_players = tuple(
            replace(item, hand=new_hand) if item.player_id == player_id else item
            for item in self._state.players
        )
        new_table_cards = self._state.round_state.table_cards + (
            PlayedCard(player_id=player_id, card=played_card),
        )
        current_index = self._player_index(player_id)
        next_player = updated_players[(current_index + 1) % len(updated_players)]

        self._state = replace(
            self._state,
            players=updated_players,
            current_turn_player_id=next_player.player_id,
            round_state=replace(self._state.round_state, table_cards=new_table_cards),
        )
        self._consume_partner_signal(player_id, CARD_SIGNALS)

        if len(new_table_cards) == len(updated_players):
            return self.resolve_trick()
        return self._state

    def resolve_trick(self) -> MatchState:
        """Resolve a vaza atual considerando a manilha vigente e regras de desempate.

        Returns:
            Estado atualizado com vencedor da vaza, próximo líder ou fim da mão.

        Raises:
            ValueError: Se houver menos de 4 cartas na mesa ou manilha indefinida.
        """
        table_cards = self._state.round_state.table_cards
        if len(table_cards) < len(self._state.players):
            raise ValueError('Cannot resolve trick before all 4 players play a card.')

        manilha_rank = self._state.round_state.manilha_rank
        if manilha_rank is None:
            raise ValueError('Cannot resolve trick without an active manilha_rank.')

        player_teams = {player.player_id: player.team for player in self._state.players}
        outcome, winner_player_id = resolve_trick_winner(
            table_cards=table_cards,
            manilha_rank=manilha_rank,
            player_teams=player_teams,
        )
        updated_outcomes = self._state.round_state.trick_winners + (outcome,)
        next_turn_player_id = (
            winner_player_id if winner_player_id is not None else table_cards[0].player_id
        )

        updated_round = replace(
            self._state.round_state,
            table_cards=(),
            trick_winners=updated_outcomes,
            trick_number=min(3, len(updated_outcomes) + 1),
        )
        self._state = replace(
            self._state,
            current_turn_player_id=next_turn_player_id,
            round_state=updated_round,
        )

        hand_winner = resolve_hand_winner(updated_outcomes)
        if hand_winner is not None:
            return self._finish_hand(
                winner_team=hand_winner,
                points=self._state.round_state.bet.current_value,
            )

        if len(updated_outcomes) >= 3:
            return self._finish_hand(winner_team=None, points=0)

        return self._state

    def request_truco(self, player_id: str) -> MatchState:
        """Solicita aumento de aposta (Truco, 6, 9 ou 12) em nome da dupla.

        Args:
            player_id: Identificador do jogador que solicita o aumento.

        Returns:
            Estado atualizado aguardando resposta da dupla adversária.

        Raises:
            ValueError: Se a fase não for ``PLAYING``, se estiver em Mão de 11 ou
                Mão de Ferro, se a mesma dupla pedir em sequência ou no teto (12).
        """
        if self._state.phase is not MatchPhase.PLAYING:
            raise ValueError(f'Cannot request truco during phase {self._state.phase}.')
        if self._state.round_state.is_hand_of_eleven or self._state.round_state.is_iron_hand:
            raise ValueError('Cannot request truco during Hand of Eleven or Iron Hand.')

        requester = self._state.get_player(player_id)
        next_bet = self._bet_manager.request_raise(requester.team)
        self._state = replace(
            self._state,
            round_state=replace(self._state.round_state, bet=next_bet),
            phase=MatchPhase.AWAITING_TRUCO_RESPONSE,
        )
        self._consume_partner_signal(player_id, BET_SIGNALS)
        return self._state

    def respond_truco(self, player_id: str, response: TrucoResponse) -> MatchState:
        """Processa a resposta da dupla desafiada a um pedido de truco.

        Args:
            player_id: Identificador do jogador da dupla desafiada que responde.
            response: Ação escolhida (``ACCEPT``, ``FOLD`` ou ``RAISE``).

        Returns:
            Estado atualizado da partida após processar a resposta.

        Raises:
            ValueError: Se não houver pedido pendente, se o jogador pertencer à
                dupla solicitante ou se a resposta for inválida.
        """
        bet = self._state.round_state.bet
        if self._state.phase is not MatchPhase.AWAITING_TRUCO_RESPONSE or not bet.awaiting_response:
            raise ValueError('No truco request is awaiting response.')

        responder = self._state.get_player(player_id)
        if responder.team is bet.requester_team:
            raise ValueError('Requester team cannot respond to its own truco request.')

        if response not in (TrucoResponse.ACCEPT, TrucoResponse.FOLD, TrucoResponse.RAISE):
            raise ValueError(f'Unsupported truco response: {response}.')

        self._consume_partner_signal(player_id, BET_SIGNALS)

        if response is TrucoResponse.ACCEPT:
            accepted_bet = self._bet_manager.accept()
            self._state = replace(
                self._state,
                round_state=replace(self._state.round_state, bet=accepted_bet),
                phase=MatchPhase.PLAYING,
            )
            return self._state

        if response is TrucoResponse.FOLD:
            winner_team, points = self._bet_manager.fold()
            return self._finish_hand(winner_team=winner_team, points=points)

        raised_bet = self._bet_manager.request_raise(responder.team)
        self._state = replace(
            self._state,
            round_state=replace(self._state.round_state, bet=raised_bet),
            phase=MatchPhase.AWAITING_TRUCO_RESPONSE,
        )
        return self._state

    def respond_hand_of_eleven(self, player_id: str, accept: bool) -> MatchState:
        """Processa a decisão da dupla com 11 pontos na Mão de 11.

        Args:
            player_id: Identificador do jogador pertencente à dupla com 11 pontos.
            accept: ``True`` para jogar valendo 3 pontos; ``False`` para correr
                e conceder 1 ponto à dupla adversária.

        Returns:
            Estado atualizado da partida após a decisão.

        Raises:
            ValueError: Se a partida não estiver em ``AWAITING_HAND_OF_ELEVEN``
                ou se o jogador não pertencer à dupla que está com 11 pontos.
        """
        if (
            self._state.phase is not MatchPhase.AWAITING_HAND_OF_ELEVEN
            or not self._state.round_state.is_hand_of_eleven
        ):
            raise ValueError('No Hand of Eleven decision is pending.')

        responder = self._state.get_player(player_id)
        team_at_eleven = (
            TeamId.TEAM_A if self._state.scores.team_a == WINNING_SCORE - 1 else TeamId.TEAM_B
        )
        if responder.team is not team_at_eleven:
            raise ValueError(f'Only {team_at_eleven.value} can decide on Hand of Eleven.')

        if accept:
            bet_at_three = self._bet_manager.set_current_value(3)
            self._state = replace(
                self._state,
                round_state=replace(self._state.round_state, bet=bet_at_three),
                phase=MatchPhase.PLAYING,
            )
            return self._state

        opposing_team = TeamId.TEAM_B if team_at_eleven is TeamId.TEAM_A else TeamId.TEAM_A
        return self._finish_hand(winner_team=opposing_team, points=1)

    def award_points(self, team: TeamId, points: int) -> MatchState:
        """Soma pontos ao placar da dupla e encerra a partida ao atingir 12.

        Args:
            team: Dupla que receberá a pontuação.
            points: Quantidade de pontos conquistada.

        Returns:
            Estado atualizado da partida após contabilizar a pontuação.
        """
        new_scores = self._state.scores.with_points_added(team, points)
        has_won = new_scores.for_team(team) >= WINNING_SCORE
        self._state = replace(
            self._state,
            scores=new_scores,
            phase=MatchPhase.MATCH_FINISHED if has_won else self._state.phase,
            winner_team=team if has_won else self._state.winner_team,
        )
        return self._state

    def send_signal(self, player_id: str, signal: PartnerSignal) -> MatchState:
        """Envia um sinal tático do jogador da dupla A para o bot parceiro.

        Args:
            player_id: Identificador do jogador remetente da dupla A.
            signal: Sinal tático escolhido para orientar o parceiro.

        Returns:
            Estado atualizado com ``last_signal`` e ``pending_signal`` no parceiro.

        Raises:
            ValueError: Se o remetente não pertencer à dupla A.
        """
        sender = self._state.get_player(player_id)
        if sender.team is not TeamId.TEAM_A:
            raise ValueError('Only Team A players can send partner signals.')

        updated_players = tuple(
            replace(
                player,
                bot_state=replace(
                    player.bot_state,
                    pending_signal=signal,
                    last_speech=PARTNER_SIGNAL_ACK_SPEECHES.get(signal),
                ),
            )
            if player.bot_state is not None and player.bot_state.role is BotRole.PARTNER
            else player
            for player in self._state.players
        )
        self._state = replace(
            self._state,
            players=updated_players,
            round_state=replace(self._state.round_state, last_signal=signal),
        )
        return self._state

    def reveal_card(self, context: EffectContext) -> EffectResult:
        """Revela uma carta da mão de um adversário sem duplicar revelações.

        Args:
            context: Contexto opcional com `target_player_id` e `target_card_index`.

        Returns:
            `EffectResult` indicando sucesso ou falha e os dados da carta revelada.
        """
        # Bloqueia revelação quando não há uma mão em andamento
        if self._state.phase not in _ACTIVE_HAND_PHASES:
            return EffectResult(
                success=False,
                effect_type=EffectType.REVEAL_CARD,
                message='Não é possível revelar cartas fora de uma mão ativa.',
            )

        raw_index = context.get('target_card_index')
        explicit_index: int | None = None
        if raw_index is not None:
            if isinstance(raw_index, int) and not isinstance(raw_index, bool):
                explicit_index = raw_index
            else:
                return EffectResult(
                    success=False,
                    effect_type=EffectType.REVEAL_CARD,
                    message='Índice de carta inválido para revelação.',
                )

        target, card_index, error_msg = self._resolve_reveal_target(context, explicit_index)
        if target is None or card_index is None:
            return EffectResult(
                success=False,
                effect_type=EffectType.REVEAL_CARD,
                message=error_msg,
            )

        card = target.hand[card_index]
        revealed = PlayedCard(player_id=target.player_id, card=card)
        updated_revealed = self._state.round_state.revealed_cards + (revealed,)
        self._state = replace(
            self._state,
            round_state=replace(
                self._state.round_state,
                revealed_cards=updated_revealed,
            ),
        )
        return EffectResult(
            success=True,
            effect_type=EffectType.REVEAL_CARD,
            message=f'Carta revelada de {target.name}.',
            data={'target_player_id': target.player_id, 'card': card},
        )

    def cancel_truco(self, context: EffectContext) -> EffectResult:
        """Anula um pedido de aumento de aposta pendente feito pelos adversários.

        Args:
            context: Dicionário com parâmetros contextuais da ativação.

        Returns:
            `EffectResult` indicando se o pedido pendente foi anulado.
        """
        _ = context
        bet = self._state.round_state.bet
        if self._state.phase is not MatchPhase.AWAITING_TRUCO_RESPONSE or not bet.awaiting_response:
            return EffectResult(
                success=False,
                effect_type=EffectType.CANCEL_TRUCO,
                message='Não há pedido de truco pendente para anular.',
            )

        # Garante que o jogador não anule um truco pedido pela própria dupla
        if bet.requester_team is not TeamId.TEAM_B:
            return EffectResult(
                success=False,
                effect_type=EffectType.CANCEL_TRUCO,
                message='Apenas pedidos de truco dos adversários podem ser anulados.',
            )

        restored_bet = self._bet_manager.cancel_pending_raise()
        self._state = replace(
            self._state,
            round_state=replace(self._state.round_state, bet=restored_bet),
            phase=MatchPhase.PLAYING,
        )
        return EffectResult(
            success=True,
            effect_type=EffectType.CANCEL_TRUCO,
            message='Pedido de truco anulado com sucesso.',
            data={'current_value': restored_bet.current_value},
        )

    def swap_vira(self, context: EffectContext) -> EffectResult:
        """Troca a carta vira da mão atual garantindo mudança efetiva de manilha.

        Cartas compradas do baralho com o mesmo ``rank`` da vira atual são devolvidas
        ao fundo do baralho. Caso não exista nenhuma carta de ``rank`` diferente
        disponível no baralho, retorna ``EffectResult(success=False, ...)`` sem
        consumir o item nem alterar a vira atual.

        Args:
            context: Dicionário com parâmetros contextuais da ativação.

        Returns:
            `EffectResult` com a nova vira e o novo rank da manilha.
        """
        _ = context
        # Restringe a troca da vira à fase ativa de jogadas (bloqueia Mão de 11)
        if self._state.phase is not MatchPhase.PLAYING:
            return EffectResult(
                success=False,
                effect_type=EffectType.SWAP_VIRA,
                message='Só é possível trocar a vira durante a fase de jogadas.',
            )

        current_vira = self._state.round_state.vira
        skipped_cards: list[Card] = []

        while True:
            try:
                candidate_vira, candidate_manilha = self._draw_next_vira_tracking_order()
            except ValueError:
                self._return_cards_to_deck_bottom(skipped_cards)
                return EffectResult(
                    success=False,
                    effect_type=EffectType.SWAP_VIRA,
                    message='Não há cartas de valor diferente no baralho para trocar a vira.',
                )

            if current_vira is None or candidate_vira.rank != current_vira.rank:
                new_vira = candidate_vira
                new_manilha_rank = candidate_manilha
                break

            skipped_cards.append(candidate_vira)

        self._return_cards_to_deck_bottom(skipped_cards)
        self._state = replace(
            self._state,
            round_state=replace(
                self._state.round_state,
                vira=new_vira,
                manilha_rank=new_manilha_rank,
            ),
        )
        return EffectResult(
            success=True,
            effect_type=EffectType.SWAP_VIRA,
            message='Carta vira trocada com sucesso.',
            data={'vira': new_vira, 'manilha_rank': new_manilha_rank},
        )

    def apply_item(self, item_id: str, context: ItemEffectContext) -> ItemEffectResult:
        """Aplica o efeito de um item especial no estado atual da partida.

        Args:
            item_id: Identificador único do item acionado.
            context: Contexto com jogador acionador e alvo opcional.

        Returns:
            Resultado estruturado indicando se o efeito foi aplicado.

        Raises:
            ValueError: Se `item_id` estiver vazio ou `context.player_id`
                não existir na mesa.
        """
        if not item_id.strip():
            raise ValueError('item_id cannot be empty.')
        self._state.get_player(context.player_id)

        hook_context: EffectContext = {'player_id': context.player_id}
        if context.target_player_id is not None:
            hook_context['target_player_id'] = context.target_player_id
        if context.target_card_index is not None:
            hook_context['target_card_index'] = context.target_card_index

        result: EffectResult | None = None
        if item_id in _REVEAL_ITEM_IDS:
            result = self.reveal_card(hook_context)
        elif item_id in _CANCEL_TRUCO_ITEM_IDS:
            result = self.cancel_truco(hook_context)
        elif item_id in _SWAP_VIRA_ITEM_IDS:
            result = self.swap_vira(hook_context)

        if result is not None:
            return ItemEffectResult(
                applied=result.success,
                item_id=item_id,
                message=result.message,
            )

        return ItemEffectResult(
            applied=False,
            item_id=item_id,
            message=f'Item {item_id} não possui efeito implementado no motor.',
        )

    def set_bot_feedback(
        self,
        player_id: str,
        speech: str | None = None,
        is_bluffing: bool | None = None,
        tell: str | None | _UnsetTell = _UNSET_TELL,
    ) -> MatchState:
        """Registra fala, status de blefe e tique no ``BotState`` do jogador informado.

        Args:
            player_id: Identificador do jogador controlado por bot.
            speech: Fala opcional a persistir em ``last_speech`` quando não nula.
            is_bluffing: Estado opcional de blefe a persistir quando não nulo.
            tell: Tique visível opcional. Quando omitido, preserva o valor atual;
                quando informado (inclusive ``None``), substitui o tique registrado.

        Returns:
            Estado atualizado da partida após registrar o feedback do bot.
        """
        player = self._state.get_player(player_id)
        if player.bot_state is not None:
            new_tell = player.bot_state.tell if isinstance(tell, _UnsetTell) else tell
            player = replace(
                player,
                bot_state=replace(
                    player.bot_state,
                    last_speech=player.bot_state.last_speech if speech is None else speech,
                    is_bluffing=(
                        player.bot_state.is_bluffing if is_bluffing is None else is_bluffing
                    ),
                    tell=new_tell,
                ),
            )
            self._state = replace(
                self._state,
                players=tuple(
                    player if p.player_id == player_id else p for p in self._state.players
                ),
            )
        return self._state

    def apply_bot_decision(self, player_id: str, decision: BotDecision) -> MatchState:
        """Executa uma ``BotDecision`` no motor e persiste fala, blefe e tique.

        Args:
            player_id: Identificador do bot responsável pela ação.
            decision: Decisão estruturada produzida pela política do bot.

        Returns:
            Estado atualizado da partida após executar a ação e gravar o feedback.

        Raises:
            ValueError: Se a ação for incompatível com a fase atual ou não
                possuir ``card_index`` quando exigido.
        """
        if self._state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
            if decision.action is BotActionType.ACCEPT_HAND_OF_ELEVEN:
                self.respond_hand_of_eleven(player_id, True)
            elif decision.action is BotActionType.FOLD_HAND_OF_ELEVEN:
                self.respond_hand_of_eleven(player_id, False)
            else:
                raise ValueError(f'Invalid action for Hand of Eleven: {decision.action}.')
        elif decision.action is BotActionType.PLAY_CARD:
            if decision.card_index is None:
                raise ValueError('PLAY_CARD decision requires a card_index.')
            self.play_card(player_id, decision.card_index)
        elif decision.action is BotActionType.REQUEST_TRUCO:
            self.request_truco(player_id)
        else:
            response_map = {
                BotActionType.ACCEPT_TRUCO: TrucoResponse.ACCEPT,
                BotActionType.FOLD_TRUCO: TrucoResponse.FOLD,
                BotActionType.RAISE_TRUCO: TrucoResponse.RAISE,
            }
            response = response_map.get(decision.action)
            if response is None:
                raise ValueError(f'Unsupported bot action: {decision.action}.')
            self.respond_truco(player_id, response)

        return self.set_bot_feedback(
            player_id,
            speech=decision.speech,
            is_bluffing=decision.is_bluff,
            tell=decision.tell,
        )

    def resolve_bot_hand_of_eleven(self, policy: BotPolicy | None = None) -> MatchState:
        """Resolve automaticamente a Mão de 11 quando a dupla com 11 pontos é de bots.

        Args:
            policy: Política opcional de decisão para sobrescrever a padrão do motor.

        Returns:
            Estado atualizado após aceitar ou correr na Mão de 11.

        Raises:
            ValueError: Se não houver Mão de 11 pendente, se a dupla com 11 tiver
                jogador humano ou se não houver bot disponível na dupla.
        """
        # Garante que a partida esteja aguardando decisão de Mão de 11
        if (
            self._state.phase is not MatchPhase.AWAITING_HAND_OF_ELEVEN
            or not self._state.round_state.is_hand_of_eleven
        ):
            raise ValueError('No Hand of Eleven decision is pending.')

        # Identifica a dupla com 11 pontos e impede resolução automática se houver humano
        team_at_eleven = (
            TeamId.TEAM_A if self._state.scores.team_a == WINNING_SCORE - 1 else TeamId.TEAM_B
        )
        if self._team_has_human(team_at_eleven):
            raise ValueError(
                f'Cannot auto-resolve Hand of Eleven for {team_at_eleven.value} '
                'with a human player.'
            )
        decider = self._select_team_bot(team_at_eleven)
        if decider is None or decider.bot_state is None:
            raise ValueError(f'No bot available in {team_at_eleven.value} for Hand of Eleven.')

        active_policy = policy if policy is not None else self._bot_policy
        decision = active_policy.decide(self._state, decider.bot_state)

        if decision.action not in (
            BotActionType.ACCEPT_HAND_OF_ELEVEN,
            BotActionType.FOLD_HAND_OF_ELEVEN,
        ):
            accept = (
                active_policy.decide_hand_of_eleven(self._state, decider.bot_state)
                if isinstance(active_policy, TrucoBotPolicy)
                else True
            )
            decision = replace(
                decision,
                action=(
                    BotActionType.ACCEPT_HAND_OF_ELEVEN
                    if accept
                    else BotActionType.FOLD_HAND_OF_ELEVEN
                ),
            )

        return self.apply_bot_decision(decider.player_id, decision)

    def step_bot_turn(self, policy: BotPolicy | None = None) -> MatchState:
        """Executa uma única ação autônoma de bot aplicável ao estado atual.

        Args:
            policy: Política opcional de decisão para sobrescrever a padrão do motor.

        Returns:
            Estado atualizado da partida (ou inalterado se aguardar jogador humano).
        """
        # Não executa ações automáticas se a mão ou a partida já terminaram
        if self._state.is_finished or self._state.phase is MatchPhase.HAND_FINISHED:
            return self._state

        active_policy = policy if policy is not None else self._bot_policy

        # Resolve Mão de 11 automaticamente apenas quando a dupla não tem humano
        if self._state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN:
            team_at_eleven = (
                TeamId.TEAM_A if self._state.scores.team_a == WINNING_SCORE - 1 else TeamId.TEAM_B
            )
            if self._team_has_human(team_at_eleven):
                return self._state
            return self.resolve_bot_hand_of_eleven(policy=active_policy)

        # Responde ao pedido de truco se a dupla desafiada for controlada por bots
        if self._state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE:
            requester_team = self._state.round_state.bet.requester_team
            if requester_team is None:
                return self._state
            challenged_team = TeamId.TEAM_B if requester_team is TeamId.TEAM_A else TeamId.TEAM_A
            if self._team_has_human(challenged_team):
                return self._state

            responder = self._select_team_bot(challenged_team)
            if responder is None or responder.bot_state is None:
                return self._state

            decision = active_policy.decide(self._state, responder.bot_state)
            if decision.action not in (
                BotActionType.ACCEPT_TRUCO,
                BotActionType.FOLD_TRUCO,
                BotActionType.RAISE_TRUCO,
            ):
                decision = replace(decision, action=BotActionType.ACCEPT_TRUCO)
            return self.apply_bot_decision(responder.player_id, decision)

        # Executa a jogada ou pedido de truco quando o turno atual é de um bot
        if self._state.phase is MatchPhase.PLAYING:
            current = self._state.current_player
            if current.is_human or current.bot_state is None:
                return self._state

            decision = active_policy.decide(self._state, current.bot_state)
            if decision.action is BotActionType.REQUEST_TRUCO or (
                decision.action is BotActionType.PLAY_CARD and decision.card_index is not None
            ):
                return self.apply_bot_decision(current.player_id, decision)

        return self._state

    def run_bot_turns(
        self,
        policy: BotPolicy | None = None,
        max_steps: int = 32,
    ) -> MatchState:
        """Avança turnos consecutivos de bots até exigir ação humana ou encerrar a mão.

        Args:
            policy: Política opcional de decisão para sobrescrever a padrão do motor.
            max_steps: Limite de segurança de passos consecutivos executados.

        Returns:
            Estado atualizado da partida após concluir a sequência de bots.
        """
        # Avança até o estado estabilizar (turno humano, fim da mão ou limite de segurança)
        for _ in range(max_steps):
            previous_state = self._state
            next_state = self.step_bot_turn(policy=policy)
            if next_state == previous_state:
                break
        return self._state

    def _get_deck_storage(self) -> list[Card] | None:
        """Obtém a lista interna de cartas do baralho quando exposta pela implementação."""
        for attr_name in ('_cards', 'cards'):
            storage = getattr(self._deck, attr_name, None)
            if isinstance(storage, list):
                return storage
        return None

    def _draw_next_vira_tracking_order(self) -> tuple[Card, CardRank]:
        """Compra a próxima vira e identifica se a compra ocorre pelo fim ou início da lista."""
        storage = self._get_deck_storage()
        before_first = storage[0] if storage else None
        before_last = storage[-1] if storage else None
        before_len = len(storage) if storage is not None else 0

        candidate_vira, candidate_manilha = self.draw_vira()

        if storage is not None and len(storage) == before_len - 1:
            if before_last == candidate_vira and (not storage or storage[-1] != before_last):
                self._deck_pops_from_end = True
            elif before_first == candidate_vira and (not storage or storage[0] != before_first):
                self._deck_pops_from_end = False

        return (candidate_vira, candidate_manilha)

    def _return_cards_to_deck_bottom(self, cards: list[Card]) -> None:
        """Devolve cartas descartadas ao fundo do baralho preservando a direção de compra."""
        if not cards:
            return
        storage = self._get_deck_storage()
        if storage is None:
            return
        if self._deck_pops_from_end:
            for card in cards:
                storage.insert(0, card)
        else:
            storage.extend(cards)

    def _team_has_human(self, team: TeamId) -> bool:
        """Verifica se a dupla informada possui um jogador humano."""
        return any(player.team is team and player.is_human for player in self._state.players)

    def _select_team_bot(self, team: TeamId) -> PlayerState | None:
        """Seleciona o bot principal da dupla (priorizando ``BotRole.BOSS``)."""
        team_bots = [
            player
            for player in self._state.players
            if player.team is team and not player.is_human and player.bot_state is not None
        ]
        if not team_bots:
            return None

        # Prioriza a decisão do Boss quando ele estiver na mesa
        for bot_player in team_bots:
            if bot_player.bot_state is not None and bot_player.bot_state.role is BotRole.BOSS:
                return bot_player
        return team_bots[0]

    def _resolve_reveal_target(
        self,
        context: EffectContext,
        explicit_index: int | None,
    ) -> tuple[PlayerState | None, int | None, str]:
        """Seleciona o adversário e o índice da carta ainda não revelada."""
        already_revealed = set(self._state.round_state.revealed_cards)
        raw_target_id = context.get('target_player_id')

        if raw_target_id is not None:
            if not isinstance(raw_target_id, str) or not raw_target_id:
                return (None, None, 'Jogador alvo inválido.')
            try:
                target = self._state.get_player(raw_target_id)
            except ValueError:
                return (None, None, f'Jogador alvo não encontrado: {raw_target_id}.')

            # Impede revelar cartas da própria dupla (Gartô ou parceiro)
            if target.team is not TeamId.TEAM_B:
                return (None, None, 'Só é possível revelar cartas dos adversários.')
            if not target.hand:
                return (None, None, f'{target.name} não possui cartas na mão.')

            if explicit_index is not None:
                if explicit_index < 0 or explicit_index >= len(target.hand):
                    return (None, None, f'Índice de carta inválido para {target.name}.')
                candidate = PlayedCard(
                    player_id=target.player_id,
                    card=target.hand[explicit_index],
                )
                if candidate in already_revealed:
                    return (None, None, f'Essa carta de {target.name} já foi revelada.')
                return (target, explicit_index, '')

            for idx, card in enumerate(target.hand):
                if PlayedCard(player_id=target.player_id, card=card) not in already_revealed:
                    return (target, idx, '')
            return (None, None, f'Todas as cartas de {target.name} já foram reveladas.')

        rivals = [player for player in self._state.players if player.team is TeamId.TEAM_B]
        if explicit_index is not None:
            for rival in rivals:
                if 0 <= explicit_index < len(rival.hand):
                    candidate = PlayedCard(
                        player_id=rival.player_id,
                        card=rival.hand[explicit_index],
                    )
                    if candidate not in already_revealed:
                        return (rival, explicit_index, '')
            return (None, None, 'Nenhuma carta disponível nesse índice para revelar.')

        # Sem índice explícito, percorre os rivais até achar a primeira carta ainda oculta
        for rival in rivals:
            for idx, card in enumerate(rival.hand):
                if PlayedCard(player_id=rival.player_id, card=card) not in already_revealed:
                    return (rival, idx, '')
        return (None, None, 'Nenhum adversário possui cartas novas para revelar.')

    def _player_index(self, player_id: str) -> int:
        """Retorna o índice posicional do jogador na tupla da mesa."""
        return next(
            idx for idx, player in enumerate(self._state.players) if player.player_id == player_id
        )

    def _finish_hand(self, winner_team: TeamId | None, points: int) -> MatchState:
        """Encerra a mão atual, gira o carteador e pontua caso haja vencedor."""
        dealer_index = self._player_index(self._state.dealer_player_id)
        next_dealer = self._state.players[(dealer_index + 1) % len(self._state.players)]

        self._state = replace(
            self._state,
            dealer_player_id=next_dealer.player_id,
            round_state=replace(
                self._state.round_state,
                bet=self._bet_manager.state,
            ),
            phase=MatchPhase.HAND_FINISHED,
        )
        if winner_team is not None and points > 0:
            return self.award_points(winner_team, points)
        return self._state

    def _consume_partner_signal(
        self,
        player_id: str,
        signals: tuple[PartnerSignal, ...],
    ) -> None:
        """Limpa ``pending_signal`` do parceiro caso pertença à categoria informada.

        Args:
            player_id: Identificador do jogador que executou a ação.
            signals: Tupla de sinais que devem ser consumidos por essa ação.
        """
        updated_players = tuple(
            replace(
                player,
                bot_state=replace(player.bot_state, pending_signal=None),
            )
            if (
                player.player_id == player_id
                and player.bot_state is not None
                and player.bot_state.role is BotRole.PARTNER
                and player.bot_state.pending_signal in signals
            )
            else player
            for player in self._state.players
        )
        self._state = replace(self._state, players=updated_players)
