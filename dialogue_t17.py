import textwrap

import pygame


class Dialogo:
    def __init__(self, falas, proxima_cena):
        self.proxima_cena = proxima_cena
        self.paginas = []
        for fala in falas:
            linhas = textwrap.wrap(fala["texto"], width=42)
            for inicio in range(0, len(linhas), 3):
                pagina = "\n".join(linhas[inicio:inicio + 3])
                self.paginas.append((fala["personagem"], pagina))

        self.indice = 0
        self.finalizado = False
        self.inicio = pygame.time.get_ticks()
        self.fonte = pygame.font.SysFont("monospace", 20)
        self.nome = pygame.font.Font(None, 30)
        self.ajuda = pygame.font.Font(None, 23)

    def caracteres_visiveis(self):
        texto = self.paginas[self.indice][1]
        decorrido = pygame.time.get_ticks() - self.inicio
        return min(len(texto), decorrido // 18)

    def tratar_evento(self, evento):
        clicou = evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1
        tecla = evento.type == pygame.KEYDOWN and evento.key in (pygame.K_SPACE, pygame.K_RETURN)
        if self.finalizado or not (clicou or tecla):
            return

        texto = self.paginas[self.indice][1]
        if self.caracteres_visiveis() < len(texto):
            self.inicio = pygame.time.get_ticks() - 18 * len(texto)
        elif self.indice + 1 < len(self.paginas):
            self.indice += 1
            self.inicio = pygame.time.get_ticks()
        else:
            self.finalizado = True

    def desenhar(self, tela):
        personagem, texto = self.paginas[self.indice]
        texto = texto[:self.caracteres_visiveis()]
        y = tela.get_height() - 190
        caixa = pygame.Rect(24, y, tela.get_width() - 48, 166)
        pygame.draw.rect(tela, (23, 26, 35), caixa, border_radius=12)
        pygame.draw.rect(tela, (123, 139, 165), caixa, 2, border_radius=12)

        retrato = pygame.Rect(40, y + 18, 74, 74)
        pygame.draw.rect(tela, (61, 74, 97), retrato, border_radius=8)
        inicial = self.nome.render(personagem[0].upper(), True, "white")
        tela.blit(inicial, inicial.get_rect(center=retrato.center))

        area = tela.subsurface((132, y + 14, tela.get_width() - 174, 112))
        area.blit(self.nome.render(personagem, True, (255, 213, 138)), (0, 0))
        for numero, linha in enumerate(texto.split("\n")):
            area.blit(self.fonte.render(linha, True, "white"), (0, 30 + numero * 24))

        if self.caracteres_visiveis() < len(self.paginas[self.indice][1]):
            acao = "Mostrar texto"
        elif self.indice + 1 == len(self.paginas):
            acao = "Encerrar diálogo"
        else:
            acao = "Continuar"
        dica = self.ajuda.render(f"{acao}  |  Clique, Espaço ou Enter", True, (205, 215, 230))
        tela.blit(dica, (132, y + 133))
