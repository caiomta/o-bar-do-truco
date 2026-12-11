"""Contrato da interface principal do motor de Truco Paulista 2v2."""

from typing import Protocol, runtime_checkable

from core.truco.bots import BotDecision, BotPolicy, PartnerSignal
from core.truco.cards import Card, CardRank
from core.truco.states import (
    ItemEffectContext,
    ItemEffectResult,
    MatchState,
    TeamId,
    TrucoResponse,
)


@runtime_checkable
class TrucoEngine(Protocol):
    """Protocolo que define a interface pública do motor de Truco 2v2."""

    def get_state(self) -> MatchState:
        """Retorna o snapshot atual e imutável da partida.

        Returns:
            Instância de ``MatchState`` consumida por UI e bots.
        """

    def start_hand(self) -> MatchState:
        """Inicia uma nova mão distribuindo cartas, sorteando vira e zerando vazas.

        Returns:
            Estado atualizado da partida após iniciar a mão.
        """

    def deal_cards(self) -> tuple[tuple[Card, ...], ...]:
        """Distribui três cartas para cada um dos quatro jogadores da mesa.

        Returns:
            Tupla com as mãos distribuídas para os quatro jogadores.
        """

    def draw_vira(self) -> tuple[Card, CardRank]:
        """Sorteia a carta vira e determina o valor da manilha da mão atual.

        Returns:
            Par ``(vira, manilha_rank)`` definido para a mão.
        """

    def play_card(self, player_id: str, card_index: int) -> MatchState:
        """Registra a jogada de uma carta da mão de um jogador para a mesa.

        Args:
            player_id: Identificador do jogador que está realizando a jogada.
            card_index: Índice da carta na mão atual do jogador.

        Returns:
            Estado atualizado da partida após a jogada.
        """

    def request_truco(self, player_id: str) -> MatchState:
        """Solicita aumento de aposta (Truco, 6, 9 ou 12) em nome de uma dupla.

        Args:
            player_id: Identificador do jogador que pediu o aumento.

        Returns:
            Estado atualizado da partida aguardando resposta da dupla adversária.
        """

    def respond_truco(self, player_id: str, response: TrucoResponse) -> MatchState:
        """Processa a resposta da dupla desafiada a um pedido de aumento.

        Args:
            player_id: Identificador do jogador da dupla desafiada que responde.
            response: Ação escolhida (``ACCEPT``, ``FOLD`` ou ``RAISE``).

        Returns:
            Estado atualizado da partida após a resposta ao truco.
        """

    def resolve_trick(self) -> MatchState:
        """Resolve a vaza atual após os quatro jogadores colocarem suas cartas.

        Returns:
            Estado atualizado da partida com vencedor da vaza ou fim da mão.
        """

    def award_points(self, team: TeamId, points: int) -> MatchState:
        """Soma pontos ao placar da dupla vencedora e verifica fim de partida (12).

        Args:
            team: Dupla que receberá a pontuação.
            points: Quantidade de pontos conquistada.

        Returns:
            Estado atualizado da partida após contabilizar a pontuação.
        """

    def send_signal(self, player_id: str, signal: PartnerSignal) -> MatchState:
        """Envia um sinal tático do jogador para o bot parceiro na mão atual.

        Args:
            player_id: Identificador do jogador que emite o sinal.
            signal: Sinal tático escolhido para orientar o parceiro.

        Returns:
            Estado atualizado da partida com o sinal registrado.
        """

    def apply_item(self, item_id: str, context: ItemEffectContext) -> ItemEffectResult:
        """Aplica o efeito de um item especial no estado atual da partida.

        Args:
            item_id: Identificador único do item coletável acionado.
            context: Dados do contexto de aplicação (jogador e alvo opcional).

        Returns:
            Resultado estruturado indicando se o efeito foi aplicado.
        """

    def respond_hand_of_eleven(self, player_id: str, accept: bool) -> MatchState:
        """Processa a decisão da dupla com 11 pontos na Mão de 11.

        Args:
            player_id: Identificador do jogador pertencente à dupla com 11 pontos.
            accept: ``True`` para jogar valendo 3 pontos; ``False`` para correr
                e conceder 1 ponto à dupla adversária.

        Returns:
            Estado atualizado da partida após a decisão.
        """

    def apply_bot_decision(self, player_id: str, decision: BotDecision) -> MatchState:
        """Executa uma ``BotDecision`` no motor e persiste fala, blefe e tique.

        Args:
            player_id: Identificador do bot responsável pela ação.
            decision: Decisão estruturada produzida pela política do bot.

        Returns:
            Estado atualizado da partida após executar a ação e gravar o feedback.
        """

    def step_bot_turn(self, policy: BotPolicy | None = None) -> MatchState:
        """Executa uma única ação autônoma de bot aplicável ao estado atual.

        Args:
            policy: Política opcional de decisão para sobrescrever a padrão do motor.

        Returns:
            Estado atualizado da partida (ou inalterado se aguardar jogador humano).
        """

    def resolve_bot_hand_of_eleven(self, policy: BotPolicy | None = None) -> MatchState:
        """Resolve automaticamente a Mão de 11 quando a dupla com 11 pontos é de bots.

        Args:
            policy: Política opcional de decisão para sobrescrever a padrão do motor.

        Returns:
            Estado atualizado após aceitar ou correr na Mão de 11.
        """
