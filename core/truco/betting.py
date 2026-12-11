"""Gerenciador de apostas do Truco Paulista usando ``BetState`` e ``BET_LADDER``."""

from core.truco.states import BET_LADDER, BetState, TeamId


class BetManager:
    """Controla a progressão, aceitação e recusa de apostas (1 / 3 / 6 / 9 / 12)."""

    def __init__(self, initial_state: BetState | None = None) -> None:
        """Inicializa o gerenciador com um estado de aposta inicial.

        Args:
            initial_state: Estado opcional inicial; padrão é ``BetState()`` (1 ponto).
        """
        self._state: BetState = initial_state if initial_state is not None else BetState()

    @property
    def state(self) -> BetState:
        """Retorna o snapshot imutável atual da aposta."""
        return self._state

    def reset(self) -> BetState:
        """Restaura a aposta para o valor base de 1 ponto sem pedido pendente.

        Returns:
            Novo estado imutável ``BetState`` reiniciado.
        """
        self._state = BetState()
        return self._state

    def set_current_value(self, value: int) -> BetState:
        """Define diretamente o valor garantido da mão (ex.: Mão de 11 aceita em 3).

        Args:
            value: Valor da escada ``BET_LADDER`` a atribuir à mão.

        Returns:
            Novo estado imutável ``BetState`` atualizado.
        """
        self._state = BetState(current_value=value)
        return self._state

    def cancel_pending_raise(self) -> BetState:
        """Cancela o aumento pendente mantendo ``current_value`` e ``requester_team``.

        Preserva ``requester_team`` para impedir que a dupla desafiante peça um novo
        aumento consecutivo no mesmo turno, mantendo a escada liberada para a outra
        dupla.

        Returns:
            Novo estado imutável ``BetState`` sem pedido pendente.

        Raises:
            ValueError: Se não houver aumento pendente para cancelar.
        """
        if not self._state.awaiting_response:
            raise ValueError('No truco request is awaiting response.')

        self._state = BetState(
            current_value=self._state.current_value,
            pending_value=None,
            requester_team=self._state.requester_team,
            awaiting_response=False,
        )
        return self._state

    def can_request_raise(self, team: TeamId) -> bool:
        """Verifica se a dupla informada pode pedir aumento neste momento.

        Args:
            team: Dupla que deseja solicitar o aumento.

        Returns:
            ``True`` se o pedido for válido na escada e alternar a dupla solicitante.
        """
        if self._state.requester_team is team:
            return False

        if self._state.awaiting_response:
            if self._state.pending_value is None:
                return False
            next_index = BET_LADDER.index(self._state.pending_value) + 1
            return next_index < len(BET_LADDER)

        next_index = BET_LADDER.index(self._state.current_value) + 1
        return next_index < len(BET_LADDER)

    def request_raise(self, team: TeamId) -> BetState:
        """Registra um pedido de aumento (Truco, 6, 9 ou 12) para a dupla.

        Quando já existe um aumento pendente feito pela dupla adversária, o novo
        pedido promove o valor anterior pendente para ``current_value`` e propõe
        o próximo degrau da escada.

        Args:
            team: Dupla que solicita o aumento.

        Returns:
            Novo estado imutável ``BetState`` aguardando resposta.

        Raises:
            ValueError: Se a mesma dupla pedir em sequência ou se já estiver no teto (12).
        """
        if self._state.requester_team is team:
            raise ValueError('Same team cannot request consecutive truco raises.')
        if not self.can_request_raise(team):
            raise ValueError('Bet is already at maximum value (12).')

        if self._state.awaiting_response:
            assert self._state.pending_value is not None
            new_current = self._state.pending_value
        else:
            new_current = self._state.current_value

        next_pending = BET_LADDER[BET_LADDER.index(new_current) + 1]
        self._state = BetState(
            current_value=new_current,
            pending_value=next_pending,
            requester_team=team,
            awaiting_response=True,
        )
        return self._state

    def accept(self) -> BetState:
        """Aceita o aumento pendente e promove o valor corrente da mão.

        Returns:
            Novo estado imutável ``BetState`` com o valor aceito.

        Raises:
            ValueError: Se não houver aumento pendente para aceitar.
        """
        if not self._state.awaiting_response or self._state.pending_value is None:
            raise ValueError('No truco request is awaiting response.')

        self._state = BetState(
            current_value=self._state.pending_value,
            pending_value=None,
            requester_team=self._state.requester_team,
            awaiting_response=False,
        )
        return self._state

    def fold(self) -> tuple[TeamId, int]:
        """Recusa o aumento pendente e informa quem vence os pontos atuais.

        Returns:
            Par ``(winner_team, points)`` com a dupla desafiante e os pontos
            garantidos antes do pedido recusado.

        Raises:
            ValueError: Se não houver aumento pendente para recusar.
        """
        if not self._state.awaiting_response or self._state.requester_team is None:
            raise ValueError('No truco request is awaiting response.')

        winner_team = self._state.requester_team
        points = self._state.current_value
        self._state = BetState(
            current_value=points,
            pending_value=None,
            requester_team=winner_team,
            awaiting_response=False,
        )
        return (winner_team, points)
