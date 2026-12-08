import pygame


######### função __init__ vai "preparar" a cena

class CenaDialogo:
    def __init__(self, roteiro):
        self.falas = roteiro["falas"]
        self.proxima_acao = roteiro["proxima_acao"]
        self.indice = 0
        self.fonte_nome = pygame.font.Font(None, 36)
        self.fonte_texto = pygame.font.Font(None, 28)

    @property
    def terminou(self):
        return self.indice >= len(self.falas)

    def tratar_evento(self, evento):
        apertou_tecla = (evento.type == pygame.KEYDOWN and evento.key in (pygame.K_SPACE, pygame.K_RETURN))
        clicou = (evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1)
        if (apertou_tecla or clicou) and not self.terminou:
            self.indice += 1

    def desenhar(self, tela):
        if self.terminou:
            return

        fala = self.falas[self.indice]
        caixa = pygame.Rect(40, tela.get_height() - 220, tela.get_width() - 80, 180)
        pygame.draw.rect(tela, (30, 25, 25), caixa, border_radius=12)
        pygame.draw.rect(tela, (230, 180, 90), caixa, 2, border_radius=12)

        x = caixa.x + 24
        nome = self.fonte_nome.render(fala["personagem"], True, (230, 180, 90))
        tela.blit(nome, (x, caixa.y + 18))

        # outra linha começa quando a próxima palavra ultrapassa a caixa
        
        y = caixa.y + 62
        linha = ""
        for palavra in fala["texto"].split():
            candidata = f"{linha} {palavra}".strip()
            if linha and self.fonte_texto.size(candidata)[0] > caixa.width - 48:
                texto = self.fonte_texto.render(linha, True, (255, 255, 255))
                tela.blit(texto, (x, y))
                y += self.fonte_texto.get_linesize()
                linha = palavra
            else:
                linha = candidata

        texto = self.fonte_texto.render(linha, True, (255, 255, 255))
        tela.blit(texto, (x, y))