"""Stubs e mocks determinísticos/stateful do motor de Truco 2v2 para UI e bots."""

from dataclasses import replace

from core.truco.bots import (
    BotActionType,
    BotDecision,
    BotRole,
    BotState,
    PartnerSignal,
)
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

_MOCK_VIRA = Card(rank=CardRank.FOUR, suit=CardSuit.CLUBS)
_MOCK_MANILHA_RANK = CardRank.FIVE

_MOCK_HANDS: tuple[tuple[Card, ...], ...] = (
    (
        Card(rank=CardRank.FIVE, suit=CardSuit.CLUBS),
        Card(rank=CardRank.THREE, suit=CardSuit.HEARTS),
        Card(rank=CardRank.SEVEN, suit=CardSuit.DIAMONDS),
    ),
    (
        Card(rank=CardRank.ACE, suit=CardSuit.SPADES),
        Card(rank=CardRank.KING, suit=CardSuit.HEARTS),
        Card(rank=CardRank.SIX, suit=CardSuit.CLUBS),
    ),
    (
        Card(rank=CardRank.TWO, suit=CardSuit.DIAMONDS),
        Card(rank=CardRank.QUEEN, suit=CardSuit.SPADES),
        Card(rank=CardRank.FIVE, suit=CardSuit.HEARTS),
    ),
    (
        Card(rank=CardRank.JACK, suit=CardSuit.CLUBS),
        Card(rank=CardRank.THREE, suit=CardSuit.SPADES),
        Card(rank=CardRank.FOUR, suit=CardSuit.DIAMONDS),
    ),
)


class MockDeck:
    """Stub determinístico de baralho que entrega cartas fixas válidas."""

    def __init__(self) -> None:
        """Inicializa o baralho mockado pronto para distribuir mãos."""
        self._vira: Card = _MOCK_VIRA

    def reset(self) -> None:
        """Reinicia o baralho mockado para o estado padrão."""
        self._vira = _MOCK_VIRA

    def shuffle(self) -> None:
        """Mantém a ordem determinística no mock sem embaralhamento real."""

    def draw_vira(self) -> Card:
        """Retorna a carta vira determinística do mock.

        Returns:
            Carta fixa usada como vira de referência pela UI.
        """
        return self._vira

    def deal(
        self,
        player_count: int = 4,
        cards_per_player: int = 3,
    ) -> tuple[tuple[Card, ...], ...]:
        """Entrega mãos fixas e válidas para os jogadores da mesa.

        Args:
            player_count: Quantidade de jogadores solicitada.
            cards_per_player: Quantidade de cartas por mão.

        Returns:
            Tupla contendo as mãos determinísticas do mock.

        Raises:
            ValueError: Se a solicitação exceder os dados fixos do mock.
        """
        if player_count < 1 or player_count > len(_MOCK_HANDS):
            raise ValueError(f'MockDeck supports 1 to {len(_MOCK_HANDS)} players.')
        if cards_per_player < 1 or cards_per_player > 3:
            raise ValueError('MockDeck supports 1 to 3 cards per player.')
        return tuple(hand[:cards_per_player] for hand in _MOCK_HANDS[:player_count])


class MockBotPolicy:
    """Política stub determinística para bots responderem durante testes de UI."""

    def decide(self, match_state: MatchState, bot_state: BotState) -> BotDecision:
        """Escolhe sempre jogar a primeira carta com uma fala de exemplo.

        Args:
            match_state: Snapshot atual da partida.
            bot_state: Estado do bot que está decidindo.

        Returns:
            Decisão fixa de jogar a carta de índice 0.
        """
        del match_state
        speech = bot_state.speech_pool[0] if bot_state.speech_pool else 'Truco, marreco!'
        return BotDecision(
            action=BotActionType.PLAY_CARD,
            card_index=0,
            speech=speech,
            is_bluff=bot_state.is_bluffing,
        )


def _build_default_players() -> tuple[PlayerState, ...]:
    """Cria os quatro jogadores padrão da mesa 2v2 do mock."""
    return (
        PlayerState(
            player_id='barto',
            name='Bartô',
            team=TeamId.TEAM_A,
            seat=SeatPosition.BOTTOM,
            is_human=True,
            bot_state=None,
        ),
        PlayerState(
            player_id='rival_1',
            name='Zé da Mesa',
            team=TeamId.TEAM_B,
            seat=SeatPosition.RIGHT,
            is_human=False,
            bot_state=BotState(
                player_id='rival_1',
                role=BotRole.OPPONENT,
                bluff_tendency=0.35,
                speech_pool=('Truco, marreco!', 'Quero ver cobrir essa!'),
            ),
        ),
        PlayerState(
            player_id='partner',
            name='Parceiro',
            team=TeamId.TEAM_A,
            seat=SeatPosition.TOP,
            is_human=False,
            bot_state=BotState(
                player_id='partner',
                role=BotRole.PARTNER,
                bluff_tendency=0.15,
                speech_pool=('Confia no parceiro!', 'Deixa comigo!'),
            ),
        ),
        PlayerState(
            player_id='rival_2',
            name='Chico Blefe',
            team=TeamId.TEAM_B,
            seat=SeatPosition.LEFT,
            is_human=False,
            bot_state=BotState(
                player_id='rival_2',
                role=BotRole.OPPONENT,
                bluff_tendency=0.6,
                speech_pool=('Essa rodada já é nossa!', 'Pode mandar que eu aceito!'),
            ),
        ),
    )


def _resolve_mock_hand_winner(outcomes: tuple[TrickOutcome, ...]) -> TeamId | None:
    """Resolve o vencedor de uma mão a partir da sequência de resultados das vazas."""
    if not outcomes:
        return None

    team_a_wins = outcomes.count(TrickOutcome.TEAM_A)
    team_b_wins = outcomes.count(TrickOutcome.TEAM_B)
    if team_a_wins >= 2:
        return TeamId.TEAM_A
    if team_b_wins >= 2:
        return TeamId.TEAM_B

    if len(outcomes) >= 2:
        if outcomes[0] is TrickOutcome.DRAW and outcomes[1] is not TrickOutcome.DRAW:
            return TeamId.TEAM_A if outcomes[1] is TrickOutcome.TEAM_A else TeamId.TEAM_B
        if outcomes[0] is not TrickOutcome.DRAW and outcomes[1] is TrickOutcome.DRAW:
            return TeamId.TEAM_A if outcomes[0] is TrickOutcome.TEAM_A else TeamId.TEAM_B

    if len(outcomes) == 3:
        if outcomes[2] is TrickOutcome.TEAM_A:
            return TeamId.TEAM_A
        if outcomes[2] is TrickOutcome.TEAM_B:
            return TeamId.TEAM_B
        if outcomes[0] is not TrickOutcome.DRAW:
            return TeamId.TEAM_A if outcomes[0] is TrickOutcome.TEAM_A else TeamId.TEAM_B

    return None


class MockTrucoEngine:
    """Implementação stateful leve de ``TrucoEngine`` para desenvolvimento da UI."""

    def __init__(
        self,
        deck: MockDeck | None = None,
        mock_trick_outcomes: tuple[TrickOutcome, ...] | None = None,
    ) -> None:
        """Inicializa o motor mockado já com a primeira mão pronta para leitura.

        Args:
            deck: Provedor de cartas opcional (usa ``MockDeck`` por padrão).
            mock_trick_outcomes: Sequência opcional de vencedores das vazas para
                simular vitórias e empates de forma previsível em testes/UI.
        """
        self._deck = deck if deck is not None else MockDeck()
        self._mock_trick_outcomes = mock_trick_outcomes or (
            TrickOutcome.TEAM_A,
            TrickOutcome.TEAM_B,
            TrickOutcome.TEAM_A,
        )
        players = _build_default_players()
        self._state = MatchState(
            players=players,
            scores=TeamScores(),
            current_turn_player_id=players[0].player_id,
            dealer_player_id=players[-1].player_id,
            round_state=RoundState(),
            phase=MatchPhase.WAITING_START,
            winner_team=None,
        )
        self.start_hand()

    def get_state(self) -> MatchState:
        """Retorna o snapshot atual e imutável da partida.

        Returns:
            Estado ``MatchState`` pronto para renderização pela UI.
        """
        return self._state

    def start_hand(self) -> MatchState:
        """Prepara uma nova mão distribuindo cartas e sorteando vira e manilha.

        Returns:
            Estado atualizado da partida na fase ``PLAYING``.

        Raises:
            ValueError: Se a partida já estiver encerrada.
        """
        if self._state.is_finished:
            raise ValueError('Cannot start a new hand after match has finished.')

        self._deck.reset()
        self._deck.shuffle()
        hands = self.deal_cards()
        vira, manilha_rank = self.draw_vira()

        updated_players = tuple(
            replace(player, hand=hands[idx]) for idx, player in enumerate(self._state.players)
        )
        next_hand_number = self._state.round_state.hand_number + 1
        dealer_index = next(
            idx
            for idx, player in enumerate(updated_players)
            if player.player_id == self._state.dealer_player_id
        )
        first_player = updated_players[(dealer_index + 1) % len(updated_players)]

        self._state = replace(
            self._state,
            players=updated_players,
            current_turn_player_id=first_player.player_id,
            round_state=RoundState(
                hand_number=next_hand_number,
                trick_number=1,
                vira=vira,
                manilha_rank=manilha_rank,
                bet=BetState(),
            ),
            phase=MatchPhase.PLAYING,
        )
        return self._state

    def deal_cards(self) -> tuple[tuple[Card, ...], ...]:
        """Distribui 3 cartas para cada um dos 4 jogadores usando o baralho mock.

        Returns:
            Tupla com as quatro mãos distribuídas.
        """
        return self._deck.deal(player_count=4, cards_per_player=3)

    def draw_vira(self) -> tuple[Card, CardRank]:
        """Retorna a carta vira e o rank de manilha fixo do mock.

        Returns:
            Par ``(vira, manilha_rank)``.
        """
        vira = self._deck.draw_vira()
        return (vira, _MOCK_MANILHA_RANK)

    def play_card(self, player_id: str, card_index: int) -> MatchState:
        """Move uma carta da mão do jogador para a mesa e avança o turno.

        Args:
            player_id: Identificador do jogador da vez.
            card_index: Índice da carta na mão atual do jogador.

        Returns:
            Estado atualizado da partida após a jogada (ou após resolver a vaza).

        Raises:
            ValueError: Se a fase não permitir jogada, se não for a vez do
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
        current_index = next(
            idx for idx, item in enumerate(updated_players) if item.player_id == player_id
        )
        next_player = updated_players[(current_index + 1) % len(updated_players)]

        self._state = replace(
            self._state,
            players=updated_players,
            current_turn_player_id=next_player.player_id,
            round_state=replace(self._state.round_state, table_cards=new_table_cards),
        )

        if len(new_table_cards) == len(updated_players):
            return self.resolve_trick()
        return self._state

    def resolve_trick(self) -> MatchState:
        """Fecha a vaza atual utilizando os desfechos configurados no mock.

        Returns:
            Estado atualizado com a mesa limpa e eventual pontuação da mão.

        Raises:
            ValueError: Se houver menos de 4 cartas na mesa.
        """
        player_count = len(self._state.players)
        if len(self._state.round_state.table_cards) < player_count:
            raise ValueError('Cannot resolve trick before all 4 players play a card.')

        trick_index = len(self._state.round_state.trick_winners)
        outcome = self._mock_trick_outcomes[min(trick_index, len(self._mock_trick_outcomes) - 1)]
        updated_outcomes = self._state.round_state.trick_winners + (outcome,)
        hand_winner = _resolve_mock_hand_winner(updated_outcomes)

        updated_round = replace(
            self._state.round_state,
            table_cards=(),
            trick_winners=updated_outcomes,
            trick_number=min(3, len(updated_outcomes) + 1),
        )
        self._state = replace(self._state, round_state=updated_round)

        if hand_winner is not None:
            return self._finish_hand(
                winner_team=hand_winner,
                points=self._state.round_state.bet.current_value,
            )

        if len(updated_outcomes) >= 3:
            return self._finish_hand(winner_team=None, points=0)

        return self._state

    def request_truco(self, player_id: str) -> MatchState:
        """Solicita aumento na escada 1 -> 3 -> 6 -> 9 -> 12 em nome da dupla.

        Args:
            player_id: Identificador do jogador que solicita o aumento.

        Returns:
            Estado atualizado aguardando resposta da dupla adversária.

        Raises:
            ValueError: Se a fase não for ``PLAYING``, se a mesma dupla já tiver
                pedido por último ou se a aposta já estiver no teto (12).
        """
        if self._state.phase is not MatchPhase.PLAYING:
            raise ValueError(f'Cannot request truco during phase {self._state.phase}.')

        requester = self._state.get_player(player_id)
        bet = self._state.round_state.bet
        if bet.requester_team is requester.team:
            raise ValueError('Same team cannot request consecutive truco raises.')

        current_index = BET_LADDER.index(bet.current_value)
        if current_index + 1 >= len(BET_LADDER):
            raise ValueError('Bet is already at maximum value (12).')

        next_bet = BetState(
            current_value=bet.current_value,
            pending_value=BET_LADDER[current_index + 1],
            requester_team=requester.team,
            awaiting_response=True,
        )
        self._state = replace(
            self._state,
            round_state=replace(self._state.round_state, bet=next_bet),
            phase=MatchPhase.AWAITING_TRUCO_RESPONSE,
        )
        return self._state

    def respond_truco(self, player_id: str, response: TrucoResponse) -> MatchState:
        """Processa a resposta (aceitar, correr ou subir) ao pedido de truco.

        Args:
            player_id: Identificador do jogador da dupla desafiada.
            response: Resposta ``TrucoResponse`` escolhida.

        Returns:
            Estado atualizado após processar a resposta ao aumento.

        Raises:
            ValueError: Se não houver pedido pendente, se o jogador pertencer à
                dupla solicitante ou se não for possível subir além de 12.
        """
        bet = self._state.round_state.bet
        if self._state.phase is not MatchPhase.AWAITING_TRUCO_RESPONSE or not bet.awaiting_response:
            raise ValueError('No truco request is awaiting response.')

        responder = self._state.get_player(player_id)
        if responder.team is bet.requester_team:
            raise ValueError('Requester team cannot respond to its own truco request.')

        assert bet.pending_value is not None
        assert bet.requester_team is not None

        if response is TrucoResponse.ACCEPT:
            accepted_bet = BetState(
                current_value=bet.pending_value,
                pending_value=None,
                requester_team=bet.requester_team,
                awaiting_response=False,
            )
            self._state = replace(
                self._state,
                round_state=replace(self._state.round_state, bet=accepted_bet),
                phase=MatchPhase.PLAYING,
            )
            return self._state

        if response is TrucoResponse.FOLD:
            return self._finish_hand(
                winner_team=bet.requester_team,
                points=bet.current_value,
            )

        if response is TrucoResponse.RAISE:
            pending_index = BET_LADDER.index(bet.pending_value)
            if pending_index + 1 >= len(BET_LADDER):
                raise ValueError('Cannot raise bet past maximum value (12).')
            raised_bet = BetState(
                current_value=bet.pending_value,
                pending_value=BET_LADDER[pending_index + 1],
                requester_team=responder.team,
                awaiting_response=True,
            )
            self._state = replace(
                self._state,
                round_state=replace(self._state.round_state, bet=raised_bet),
                phase=MatchPhase.AWAITING_TRUCO_RESPONSE,
            )
            return self._state

        raise ValueError(f'Unsupported truco response: {response}.')

    def award_points(self, team: TeamId, points: int) -> MatchState:
        """Soma pontos ao placar da dupla e encerra a partida ao atingir 12.

        Args:
            team: Dupla beneficiada pelos pontos.
            points: Quantidade de pontos a somar.

        Returns:
            Estado atualizado da partida.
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
        """Registra um sinal tático do jogador da dupla A para o bot parceiro.

        Args:
            player_id: Identificador do jogador que envia o sinal.
            signal: Sinal tático escolhido.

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
                bot_state=replace(player.bot_state, pending_signal=signal),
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

    def apply_item(self, item_id: str, context: ItemEffectContext) -> ItemEffectResult:
        """Stub de aplicação de item especial que valida contexto e revela cartas.

        Args:
            item_id: Identificador do item utilizado.
            context: Contexto contendo jogador acionador e alvo opcional.

        Returns:
            Resultado estruturado informando o efeito simulado no mock.

        Raises:
            ValueError: Se ``item_id`` estiver vazio ou o jogador não existir.
        """
        if not item_id.strip():
            raise ValueError('item_id cannot be empty.')
        self._state.get_player(context.player_id)

        if (
            item_id in {'reveal_card', 'revelar_carta', 'oculos_nerd'}
            and context.target_player_id is not None
        ):
            target = self._state.get_player(context.target_player_id)
            card_index = context.target_card_index or 0
            if 0 <= card_index < len(target.hand):
                revealed = PlayedCard(
                    player_id=target.player_id,
                    card=target.hand[card_index],
                )
                updated_revealed = self._state.round_state.revealed_cards + (revealed,)
                self._state = replace(
                    self._state,
                    round_state=replace(
                        self._state.round_state,
                        revealed_cards=updated_revealed,
                    ),
                )
                return ItemEffectResult(
                    applied=True,
                    item_id=item_id,
                    message=f'Carta revelada de {target.name}.',
                )

        return ItemEffectResult(
            applied=True,
            item_id=item_id,
            message=f'Efeito mockado aplicado para {item_id}.',
        )

    def _finish_hand(self, winner_team: TeamId | None, points: int) -> MatchState:
        """Encerra a mão atual, gira o carteador e pontua caso haja vencedor."""
        dealer_index = next(
            idx
            for idx, player in enumerate(self._state.players)
            if player.player_id == self._state.dealer_player_id
        )
        next_dealer = self._state.players[(dealer_index + 1) % len(self._state.players)]

        self._state = replace(
            self._state,
            dealer_player_id=next_dealer.player_id,
            round_state=replace(
                self._state.round_state,
                bet=replace(
                    self._state.round_state.bet,
                    pending_value=None,
                    awaiting_response=False,
                ),
            ),
            phase=MatchPhase.HAND_FINISHED,
        )
        if winner_team is not None and points > 0:
            return self.award_points(winner_team, points)
        return self._state
