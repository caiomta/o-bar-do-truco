import pygame

from dialogue_loader_t17 import carregar_roteiro
from dialogue_t17 import Dialogo


class Cena:
    def __init__(self, nome, roteiro):
        self.nome = nome
        self.roteiro = roteiro
        self.fichas = 0


def main():
    pygame.init()
    try:
        executar()
    finally:
        pygame.quit()


def executar():
    tela = pygame.display.set_mode((800, 450))
    pygame.display.set_caption("O Bar do Truco | Teste de diálogos")
    relogio = pygame.time.Clock()
    titulo = pygame.font.Font(None, 48)
    fonte = pygame.font.Font(None, 28)

    menu = Cena("Entrada do bar", "introducao_t17.json")
    mesa = Cena("Mesa de truco", "intervalo_t17.json")
    destinos = {"mesa": mesa, "entrada": menu}
    cena = menu
    dialogo = None
    abrir = pygame.Rect(30, 142, 260, 48)
    erro = ""

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return
            if dialogo is not None:
                dialogo.tratar_evento(evento)
                continue

            clicou = (
                evento.type == pygame.MOUSEBUTTONDOWN
                and evento.button == 1
                and abrir.collidepoint(evento.pos)
            )
            tecla = evento.type == pygame.KEYDOWN and evento.key == pygame.K_d
            if clicou or tecla:
                try:
                    falas, destino = carregar_roteiro(cena.roteiro)
                    if destino is not None and destino not in destinos:
                        raise ValueError("A próxima cena não está registrada.")
                    dialogo = Dialogo(falas, destino)
                    erro = ""
                except (OSError, ValueError) as falha:
                    erro = str(falha)
            elif evento.type == pygame.KEYDOWN and cena is mesa:
                if evento.key == pygame.K_f:
                    cena.fichas += 1
                elif evento.key == pygame.K_ESCAPE:
                    cena = menu

        # a troca so vai acontecer depois que os eventos acontecerem
        
        if dialogo is not None and dialogo.finalizado:
            if dialogo.proxima_cena is not None:
                cena = destinos[dialogo.proxima_cena]
            dialogo = None



        tela.fill((31, 53, 47))
        tela.blit(titulo.render(cena.nome, True, "white"), (30, 28))
        if cena is mesa:
            dica = f"Fichas: {cena.fichas}  |  F adiciona uma ficha  |  Esc volta à entrada"
            tela.blit(fonte.render(dica, True, "white"), (30, 90))



        if dialogo is None:
            pygame.draw.rect(tela, (61, 101, 85), abrir, border_radius=8)
            tela.blit(fonte.render("Abrir diálogo (D)", True, "white"), (46, 155))
            if erro:
                tela.blit(fonte.render(erro, True, (255, 180, 165)), (30, 210))
        else:
            dialogo.desenhar(tela)




        pygame.display.flip()
        relogio.tick(60)




if __name__ == "__main__":
    main()
