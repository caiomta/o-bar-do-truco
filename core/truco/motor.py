from core.truco.aposta import Aposta
from core.truco.baralho import Baralho
from core.truco.carta import Carta


class MotorTruco2v2:
    def __init__(self, nomes_jogadores: list[str] = None):
        """Jogadores 0 e 2 = dupla 1 | Jogadores 1 e 3 = dupla 2."""
        if nomes_jogadores is None or len(nomes_jogadores) != 4:
            self.nomes_jogadores = ['Bartô', 'Adversário 1', 'Parceiro', 'Adversário 2']
        else:
            self.nomes_jogadores = nomes_jogadores

        # Placar geral da partida (vence quem chegar em 12).
        self.placar_dupla1: int = 0
        self.placar_dupla2: int = 0

        self.baralho = Baralho()
        self.aposta = Aposta()

        # Estado da mão (partida de até 3 rodadas).
        self.maos_jogadores: list[list[Carta]] = [[], [], [], []]
        self.cartas_mesa: list[tuple[int, Carta]] = []  # Lista de tuplas (jogador, carta) representando as cartas jogadas na mesa.
        self.vitorias_rodadas: list[int] = []  # Quem venceu cada uma das rodadas (1, 2 ou empate).

        # Controle de turnos e rodadas.
        self.jogador_pe_de_mesa: int = 0  # Quem começa dando as casrtas.
        self.vez_jogador: int = 0  # Quem deve jogar a próxima carta.
        self.mao_encerrada: bool = False

        self.mao_de_onze: bool = False
        self.mao_de_ferro: bool = False
        self.aguardando_decisao11: bool = False

        # Primeira mão do jogo.
        self.iniciar_mao()

    def obter_dupla(self, jogador: int) -> int:
        """Retorna a dupla do jogador (0 ou 1)."""
        return 1 if jogador in [0, 2] else 2

    def iniciar_mao(self):
        """embaralha, tira o vira, distribui as cartas e reseta a aposta."""
        self.baralho.resetar_e_embaralhar()
        self.baralho.virar()
        self.maos_jogadores = self.baralho.distribuir(qtd_jogadores=4, cards_por_jogador=3)
        self.aposta.resetar()

        self.cartas_mesa.clear()
        self.vitorias_rodadas.clear()
        self.mao_encerrada = False

        # Verifivar se alguma dupla já chegou a 11 pontos, para ativar a regra da mão de onze.
        um_tem11 = (self.placar_dupla1 == 11) != (self.placar_dupla2 == 11)
        ambos_tem11 = self.placar_dupla1 == 11 and self.placar_dupla2 == 11


        self.mao_de_onze = um_tem11
        self.mao_de_ferro = ambos_tem11 # Ninguém pode correr, joga direto.
        self.aguardando_decisao11 = um_tem11

        self.vez_jogador = (self.jogador_pe_de_mesa + 1) % 4  # O jogador da direita que começa jogando.

    def jogar_carta(self, jogador: int, indice_carta: int) -> dict:
        """Uma jogada por jogador."""
        if self.mao_encerrada:
            raise ValueError('A mão já foi encerrada. Inicie uma nova mão.')

        if self.aguardando_decisao11:
            raise ValueError('A mão de 11 pontos está ativa. É preciso decidir se aceita ou recusa antes de jogar.')

        if jogador != self.vez_jogador:
            raise ValueError(f'É a vez do jogador {self.vez_jogador}, não do jogador {jogador}.')

        if self.aposta.aguardando_resposta:
            raise ValueError('Aposta pendente. è preciso aceitar ou correr antes de jogar.')

        # Retira a carta da mão do jogador
        carta_jogada = self.maos_jogadores[jogador].pop(indice_carta)
        self.cartas_mesa.append((jogador, carta_jogada))

        self.vez_jogador = (self.vez_jogador + 1) % 4  # Passa a vez para o próximo jogador.

        # Quando os 4 jogam, a rodada encerra.
        if len(self.cartas_mesa) == 4:
            return self.avaliar_rodada()
        return {'status': 'aguardando', 'carta_jogada': carta_jogada}

    def avaliar_rodada(self) -> dict:
        """Descobre a carta mais forte da mesa e verifica se a mão acabou."""
        maior_forca = -1
        dupla_vencedora_rodada = 0  # 0 = empate, 1 = dupla 1, 2 = dupla 2
        jogador_vencedor_rodada = -1

        for jogador, carta in self.cartas_mesa:
            forca = carta.calcular_forca(self.baralho.valor_manilha)
            if forca > maior_forca:
                maior_forca = forca
                dupla_vencedora_rodada = self.obter_dupla(jogador)
                jogador_vencedor_rodada = jogador

            elif forca == maior_forca:
                # Empate de maior força na mesa.
                if self.obter_dupla(jogador) != dupla_vencedora_rodada:
                    dupla_vencedora_rodada = 0
                    jogador_vencedor_rodada = -1

        self.vitorias_rodadas.append(dupla_vencedora_rodada)
        cartas_jogadas_rodada = list(self.cartas_mesa)
        self.cartas_mesa.clear()  # Limpa a mesa para a próxima rodada.

        # Quem ganha a rodada, começa a próxima.
        if jogador_vencedor_rodada != -1:
            self.vez_jogador = jogador_vencedor_rodada
        else:
            # Empate na rodada, quem começou a rodada anterior começa a próxima.
            self.vez_jogador = cartas_jogadas_rodada[0][0]

        dupla_vencedora_mao = self.verificar_vencedor_mao()

        # Verifica se a mão acabou (melhor de 3).
        if dupla_vencedora_mao != 0:
            self._encerrar_mao(dupla_vencedora_mao)
            return {
                'status': 'mao_encerrada',
                'dupla_vencedora_mao': dupla_vencedora_mao,
                'valor_ganho': self.aposta.valor_atual,
                'cartas_jogadas_rodada': cartas_jogadas_rodada,
            }

        elif len(self.vitorias_rodadas) == 3:
            self._encerrar_mao(0) # Empate na mão.
            return {
                'status': 'mao_encerrada',
                'dupla_vencedora_mao': 0,
                'valor_ganho': 0,
                'cartas_jogadas_rodada': cartas_jogadas_rodada,
            }

        return {
            'status': 'rodada_encerrada',
            'dupla_vencedora_rodada': dupla_vencedora_rodada,
            'cartas_jogadas_rodada': cartas_jogadas_rodada,
        }

    def verificar_vencedor_mao(self) -> int:
        """Aplica a regra oficial de desempate e vitória da mão (melhor de 3):
        - 2 vitórias -> Dupla vencedora.
        - Empate na 1ª rodada -> Quem ganha a 2ª rodada leva a mão.
        - Vitória na 1ª e empate na 2ª -> O vencedor da 1ª leva a mão.
        - Empate em todas as 3 -> Ninguém pontua.
        """  # noqa: D205
        v = self.vitorias_rodadas
        qtd = len(v)

        if qtd == 0:
            return 0  # Nenhuma rodada jogada ainda.

        if v.count(1) == 2:
            return 1  # Dupla 1 venceu a mão.
        if v.count(2) == 2:
            return 2  # Dupla 2 venceu a mão.

        # Empate na 1a, quem ganha a 2a leva a mão.
        if v[0] == 0 and qtd >= 2 and v[1] != 0:
            return v[1]

        # vencedor na 1a, empate na segunda, o vencedor da 1a leva.
        if v[0] != 0 and qtd >= 2 and v[1] == 0:
            return v[0]

        # Empate na 1a e na 2a, quem ganha a 3a leva a mão.
        if qtd == 3 and v[0] == 0 and v[1] == 0 and v[2] != 0:
            return v[2]

        if qtd == 3 and v[2] == 0 and v[0] != 0:
            return v[0]  # Empate na 3a, quem ganhou a 1a leva a mão.


        return 0  # Empate em todas as rodadas, ninguém pontua.

    def _encerrar_mao(self, dupla_vencedora_mao: int):
        """Soma a pontuação no placar e passa a vez de dar as cartas."""
        self.mao_encerrada = True
        pontos = self.aposta.valor_atual

        if dupla_vencedora_mao == 1:
            self.placar_dupla1 += pontos
        elif dupla_vencedora_mao == 2:
            self.placar_dupla2 += pontos

        self.jogador_pe_de_mesa = (self.jogador_pe_de_mesa + 1) % 4  # Passa a vez de dar as cartas para o próximo jogador.

    def pedir_truco(self, jogador: int) -> dict:
        """Valida e solicita o aumento de aposta (Truco/6/9/12)."""
        if self.mao_encerrada:
            raise ValueError('A mão já foi encerrada.')
        if self.mao_de_onze or self.mao_de_ferro:
            raise ValueError('Não é permitido pedir truco na Mão de 11 ou na Mão de Ferro.')

        dupla = self.obter_dupla(jogador)
        valor_proposto = self.aposta.pedir_aumento(dupla)
        return {
            'status': 'truco_pedido',
            'dupla_solicitante': dupla,
            'valor_proposto': valor_proposto,
        }

    def responder_truco(self, jogador: int, resposta: str) -> dict:
        """Gerencia a resposta ao truco."""
        if not self.aposta.aguardando_resposta:
            raise ValueError('Não há pedido de truco aguardando resposta.')


        dupla_resposta = self.obter_dupla(jogador)

        if dupla_resposta == self.aposta.dupla_solicitante:
            raise ValueError('Sua dupla não pode responder ao próprio pedido!')

        if resposta == 'aceitar':
            novo_valor = self.aposta.aceitar()
            return {'status': 'aceito', 'novo_valor': novo_valor}

        elif resposta == 'correr':
            pontos = self.aposta.correr()
            dupla_vencedora = 1 if dupla_resposta == 2 else 2
            self._encerrar_mao(dupla_vencedora)
            return {'status': 'correu', 'dupla_vencedora': dupla_vencedora, 'valor_ganho': pontos}

        elif resposta == 'aumentar':
            valor_proposto = self.aposta.pedir_aumento(dupla_resposta)
            return{
                'status': 'truco_aumentado',
                'dupla_solicitante': dupla_resposta,
                'valor_proposto': valor_proposto,
            }
        else:
            raise ValueError("Resposta inválida. Use 'aceitar', 'correr' ou 'aumentar'.")


    def responder_mao_de_onze(self, dupla: int, aceitar: bool) -> dict:
        """Gerencia a resposta à mão de 11 pontos."""
        if not self.aguardando_decisao11:
            raise ValueError('Não há decisão pendente para a mão de 11 pontos.')

        dupla_11 = 1 if self.placar_dupla1 == 11 else 2
        if dupla != dupla_11:
            raise ValueError(f'Apenas a dupla {dupla_11} pode decidir sobre a mão de 11 pontos.')

        self.aguardando_decisao11 = False  # A decisão foi tomada.

        if aceitar:
            self.aposta.nivel_atual = 1  # vale 3
            return {'status': 'mao_de_11_aceita', 'novo_valor': 3}
        else:
            dupla_adversaria = 2 if dupla_11 == 1 else 1
            self.aposta.nivel_atual = 0  # vale 1
            self._encerrar_mao(dupla_adversaria)
            return {'status': 'mao_de_11_recusada', 'dupla_vencedora': dupla_adversaria, 'valor_ganho': 1}

    def partida_encerrada(self) -> bool:
        """Verifica se alguma dupla chegou a 12 pontos."""
        return self.placar_dupla1 >= 12 or self.placar_dupla2 >= 12
