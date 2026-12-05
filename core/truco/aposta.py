VALORES_APOSTAS = [1, 3, 6, 9, 12]


class Aposta:
    def __init__(self):
        # Nível atual na lista de apostas(0 = 1pt, 1 = 3pts, 2 = 6pts, 3 = 9pts, 4 = 12pts).
        self.nivel_atual: int = 0

        self.dupla_solicitante: int | None = None  # Indica qual dupla solicitou a aposta. 0 = dupla 1, 1 = dupla 2, None = ninguém solicitou.

        self.aguardando_resposta: bool = False  # Indica se a aposta está aguardando resposta

    @property
    def valor_atual(self) -> int:
        """Quantos pontos a mao vale no momento."""
        return VALORES_APOSTAS[self.nivel_atual]

    @property
    def proximo_valor(self) -> int:
        """Quantos pontos a proxima aposta vale caso o aumento seja aceito."""
        if self.nivel_atual + 1 < len(VALORES_APOSTAS):
            return VALORES_APOSTAS[self.nivel_atual + 1]
        return self.valor_atual

    def pode_pedir_aumento(self, dupla: int) -> bool:
        """Verifica se a dupla pode pedir aumento (Truco/6/9/12)."""
        # Não pode pedir se a mesma dupla já fez o anterior.
        if self.dupla_solicitante is not None and self.dupla_solicitante == dupla:
            return False

        # Se já está aguardando resposta, o novo pedido sobe mais 2 níveis.
        proximo_nivel = self.nivel_atual + (2 if self.aguardando_resposta else 1)
        if proximo_nivel >= len(VALORES_APOSTAS):
            return False

        return True


    def pedir_aumento(self, dupla: int) -> int:
        """Registra a solicitação de aumento por uma dupla e retorna o valor da próxima aposta se aceita."""
        if not self.pode_pedir_aumento(dupla):
            raise ValueError(f'A dupla {dupla} não pode pedir aumento neste momento.')

        # Se estava aguardando, a dupla adversária aceitou o valor anterior  e já pediu aumento.
        if self.aguardando_resposta:
            self.nivel_atual += 1

        self.dupla_solicitante = dupla
        self.aguardando_resposta = True
        return self.proximo_valor

    def aceitar(self) -> int:
        """Aceita o aumento, atualiza o nível da aposta e retornando o novo valor."""
        if not self.aguardando_resposta:
            raise ValueError('Não há aumento pendente para aceitar.')

        self.nivel_atual += 1
        self.aguardando_resposta = False
        return self.valor_atual

    def correr(self) -> int:
        """A dupla recusa e encerra a mão. Retorna o valor que a dupla desafiante ganha. (valor_atual)."""
        if not self.aguardando_resposta:
            raise ValueError('Não há aumento pendente para recusar.')

        valor_ganho = self.valor_atual
        self.aguardando_resposta = False
        return valor_ganho

    def resetar(self):
        """Reseta a aposta para o valor inicial (1 ponto)."""
        self.nivel_atual = 0
        self.dupla_solicitante = None
        self.aguardando_resposta = False
