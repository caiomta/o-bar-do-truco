"""Overlay modal do inventário de coletáveis e itens especiais."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from core.inventory import EffectContext, TrucoEffectHooks
from data.items import EffectType, Item
from scenes.dialogue import wrap_text
from ui.assets_loader import AssetLoader
from ui.pixel_art import COIN_BY_TABLE
from ui.theme import (
    COLOR_ERROR,
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_HUD_BUTTON,
    COLOR_HUD_BUTTON_HOVER,
    COLOR_PLACEHOLDER_BG,
    COLOR_SHADOW,
    COLOR_SUCCESS,
    COLOR_TEXT,
    COLOR_TEXT_HIGHLIGHT,
    COLOR_TEXT_MUTED,
)

if TYPE_CHECKING:
    from core.game_state import GameState

# Dimensões fixas do painel e dos cards de itens (em pixels).
PANEL_W = 840
PANEL_H = 580
CARD_W = 240
CARD_H = 345
CARD_GAP = 25


class InventoryOverlay:
    """Painel modal que exibe as moedas, contadores e itens coletados pelo jogador."""

    def __init__(self, game_state: GameState, assets: AssetLoader | None = None) -> None:
        """Inicializa o painel fechado, fontes e referência ao estado global do jogo."""
        self.game_state: GameState = game_state
        self.assets: AssetLoader = assets if assets is not None else AssetLoader()

        # Inicializa as fontes uma única vez para evitar recriação a cada frame.
        if not pygame.font.get_init():
            pygame.font.init()
        self._font_title: pygame.font.Font = pygame.font.SysFont('arial', 26, bold=True)
        self._font_bold: pygame.font.Font = pygame.font.SysFont('arial', 17, bold=True)
        self._font_small: pygame.font.Font = pygame.font.SysFont('arial', 14)

        # Controle visual do modal e do card selecionado (0, 1 ou 2).
        self.is_open: bool = False
        self.selected_index: int = 0
        self.status_message: str = ''
        self.status_is_error: bool = False
        self._last_surface_size: tuple[int, int] = (1280, 720)

    def toggle(self) -> None:
        """Abre ou fecha o overlay e limpa avisos antigos."""
        self.is_open = not self.is_open
        if self.is_open:
            self.status_message = ''

    def open(self) -> None:
        """Abre o overlay do inventário."""
        self.is_open = True
        self.status_message = ''

    def close(self) -> None:
        """Fecha o overlay do inventário."""
        self.is_open = False
        self.status_message = ''

    def handle_event(
        self,
        event: pygame.event.Event,
        engine: TrucoEffectHooks | None = None,
        allow_items: bool = False,
        context: EffectContext | None = None,
    ) -> bool:
        """Processa atalhos de teclado e cliques do mouse enquanto o modal está aberto."""
        # Tecla I alterna o inventário; ESC fecha apenas se o modal já estiver aberto.
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_i:
                self.toggle()
                return True
            if event.key == pygame.K_ESCAPE and self.is_open:
                self.close()
                return True

        # Se o inventário está fechado, deixa o evento passar para a cena de fundo.
        if not self.is_open:
            return False

        items = self.game_state.inventory.list_items()
        item_count = len(items)

        if event.type == pygame.KEYDOWN:
            # Move a seleção para o card anterior (com rotação circular).
            if event.key in (pygame.K_UP, pygame.K_LEFT, pygame.K_w, pygame.K_a):
                if item_count > 0:
                    self.selected_index = (self.selected_index - 1) % item_count
                return True

            # Move a seleção para o próximo card.
            if event.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_s, pygame.K_d):
                if item_count > 0:
                    self.selected_index = (self.selected_index + 1) % item_count
                return True

            # Atalhos diretos 1, 2 e 3 para selecionar o card correspondente.
            number_keys = {
                pygame.K_1: 0,
                pygame.K_KP1: 0,
                pygame.K_2: 1,
                pygame.K_KP2: 1,
                pygame.K_3: 2,
                pygame.K_KP3: 2,
            }
            if event.key in number_keys and item_count > number_keys[event.key]:
                self.selected_index = number_keys[event.key]
                return True

            # Enter ou Espaço tenta ativar o item selecionado.
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if 0 <= self.selected_index < item_count:
                    self._activate_item(items[self.selected_index], engine, allow_items, context)
                return True

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._handle_click(event.pos, items, engine, allow_items, context)

        # Bloqueia outros eventos enquanto o modal estiver aberto.
        return True

    def _activate_item(
        self,
        item: Item,
        engine: TrucoEffectHooks | None,
        allow_items: bool,
        context: EffectContext | None = None,
    ) -> None:
        """Valida se o item pode ser usado na partida atual e dispara o efeito no motor."""
        # Os itens especiais só podem ser ativados na mesa final contra o Boss.
        if not allow_items:
            self.status_message = 'Guarde seus superpoderes para a mesa final do Sr. Ovudo Dumpty!'
            self.status_is_error = True
            return

        # Cada coletável é de uso único na campanha.
        if item.consumed:
            self.status_message = f'O item {item.name} já foi consumido!'
            self.status_is_error = True
            return

        if engine is None:
            self.status_message = 'Motor de jogo indisponível no momento.'
            self.status_is_error = True
            return

        # Aplica o efeito no motor do truco e atualiza a mensagem de retorno.
        result = self.game_state.inventory.use_item(item.id, engine, context)
        if result.success:
            self.status_message = f'Poder ativado: {result.message}'
            self.status_is_error = False
        else:
            self.status_message = f'Falha ao usar item: {result.message}'
            self.status_is_error = True

    def _panel_rect(self, width: int, height: int) -> pygame.Rect:
        """Calcula o retângulo centralizado do modal."""
        return pygame.Rect((width - PANEL_W) // 2, (height - PANEL_H) // 2, PANEL_W, PANEL_H)

    def _close_button_rect(self, panel: pygame.Rect) -> pygame.Rect:
        """Calcula a área clicável do botão fechar no canto superior direito."""
        return pygame.Rect(panel.right - 45, panel.y + 18, 30, 30)

    def _card_rects(self, panel: pygame.Rect, index: int) -> tuple[pygame.Rect, pygame.Rect]:
        """Retorna os retângulos do card e do botão de uso para o slot informado."""
        slots_y = panel.y + 128
        card_x = panel.x + 35 + index * (CARD_W + CARD_GAP)
        card = pygame.Rect(card_x, slots_y, CARD_W, CARD_H)
        button = pygame.Rect(card_x + 20, card.bottom - 45, CARD_W - 40, 32)
        return card, button

    def draw(self, surface: pygame.Surface) -> None:
        """Desenha o overlay do inventário com moedas, contadores por tipo e cards."""
        if not self.is_open:
            return

        width, height = surface.get_size()
        self._last_surface_size = (width, height)

        # Fundo escuro transparente para destacar o painel por cima da cena atual.
        backdrop = pygame.Surface((width, height), pygame.SRCALPHA)
        backdrop.fill((0, 0, 0, 180))
        surface.blit(backdrop, (0, 0))

        # Caixa principal do painel com sombra e borda.
        panel = self._panel_rect(width, height)
        pygame.draw.rect(surface, COLOR_SHADOW, panel.move(6, 6), border_radius=12)
        pygame.draw.rect(surface, COLOR_HUD_BG, panel, border_radius=12)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, panel, width=3, border_radius=12)

        # Título e botão fechar (X) no topo do painel.
        title = self._font_title.render('INVENTÁRIO DE COLETÁVEIS', True, COLOR_TEXT_HIGHLIGHT)
        surface.blit(title, (panel.x + 30, panel.y + 20))

        close_rect = self._close_button_rect(panel)
        pygame.draw.rect(surface, COLOR_HUD_BUTTON, close_rect, border_radius=6)
        pygame.draw.rect(surface, COLOR_HUD_BORDER, close_rect, width=1, border_radius=6)
        close_txt = self._font_bold.render('X', True, COLOR_TEXT)
        surface.blit(close_txt, close_txt.get_rect(center=close_rect.center))

        # Linha divisória entre o cabeçalho e o resumo de coletáveis.
        header_y = panel.y + 62
        pygame.draw.line(
            surface,
            COLOR_HUD_BORDER,
            (panel.x + 30, header_y),
            (panel.right - 30, header_y),
            1,
        )

        # Exibe moedas conquistadas e total de coletáveis no inventário.
        summary = self.game_state.inventory.summary()
        coins_text = (
            f'Moedas: {self.game_state.coins}/3   |   '
            f'Coletados: {summary["collected"]}/{summary["capacity"]} '
            f'(Disponíveis: {summary["available"]})'
        )
        coins_surf = self._font_bold.render(coins_text, True, COLOR_TEXT_HIGHLIGHT)
        surface.blit(coins_surf, (panel.x + 30, header_y + 10))

        # Desenha os ícones das moedas das mesas já derrotadas.
        for idx, table_num in enumerate((1, 2, 3)):
            if self.game_state.is_table_defeated(table_num):
                coin_icon = self.assets.item_icon(COIN_BY_TABLE[table_num], size=(24, 24))
                surface.blit(coin_icon, (panel.right - 115 + idx * 28, header_y + 7))

        # Contagem de itens coletados separados por tipo de efeito.
        items = self.game_state.inventory.list_items()
        counts = {
            EffectType.REVEAL_CARD: 0,
            EffectType.CANCEL_TRUCO: 0,
            EffectType.SWAP_VIRA: 0,
        }
        for item in items:
            if item.effect_type in counts:
                counts[item.effect_type] += 1

        types_text = (
            f'Por tipo — Revelação de Carta: {counts[EffectType.REVEAL_CARD]}/1  |  '
            f'Anulação de Truco: {counts[EffectType.CANCEL_TRUCO]}/1  |  '
            f'Troca de Vira: {counts[EffectType.SWAP_VIRA]}/1'
        )
        types_surf = self._font_small.render(types_text, True, COLOR_TEXT_MUTED)
        surface.blit(types_surf, (panel.x + 30, header_y + 36))

        # Renderiza os 3 slots de itens (preenchidos ou vazios).
        for i in range(3):
            card_rect, btn_rect = self._card_rects(panel, i)
            is_selected = i == self.selected_index
            border_color = COLOR_TEXT_HIGHLIGHT if is_selected else COLOR_HUD_BORDER

            pygame.draw.rect(surface, COLOR_PLACEHOLDER_BG, card_rect, border_radius=8)
            pygame.draw.rect(
                surface, border_color, card_rect, width=3 if is_selected else 1, border_radius=8
            )

            # Slot vazio quando o jogador ainda não venceu a mesa correspondente.
            if i >= len(items):
                empty_title = self._font_bold.render(f'Slot Mesa {i + 1}', True, COLOR_TEXT_MUTED)
                surface.blit(empty_title, (card_rect.x + 12, card_rect.y + 20))
                empty_msg = self._font_small.render('Item não coletado', True, COLOR_TEXT_MUTED)
                surface.blit(empty_msg, (card_rect.x + 12, card_rect.y + 48))
                continue

            # Cabeçalho, ícone e status (disponível ou consumido) do item.
            item = items[i]
            badge = self._font_small.render(f'Mesa {item.source_table}', True, COLOR_TEXT_MUTED)
            surface.blit(badge, (card_rect.x + 12, card_rect.y + 10))

            icon = self.assets.item_icon(item.id, size=(64, 64))
            surface.blit(icon, icon.get_rect(center=(card_rect.centerx, card_rect.y + 60)))

            name_surf = self._font_bold.render(item.name, True, COLOR_TEXT)
            surface.blit(name_surf, (card_rect.x + 12, card_rect.y + 102))

            status_color = COLOR_ERROR if item.consumed else COLOR_SUCCESS
            status_label = 'Status: CONSUMIDO' if item.consumed else 'Status: DISPONÍVEL'
            status_surf = self._font_small.render(status_label, True, status_color)
            surface.blit(status_surf, (card_rect.x + 12, card_rect.y + 125))

            pygame.draw.line(
                surface,
                COLOR_HUD_BORDER,
                (card_rect.x + 10, card_rect.y + 148),
                (card_rect.right - 10, card_rect.y + 148),
                1,
            )

            # Quebra a descrição do efeito para caber dentro da largura do card.
            desc_y = card_rect.y + 158
            for line in wrap_text(item.description, self._font_small, CARD_W - 24):
                surface.blit(
                    self._font_small.render(line, True, COLOR_TEXT_MUTED),
                    (card_rect.x + 12, desc_y),
                )
                desc_y += self._font_small.get_linesize()

            # Botão de ativação na base do card.
            btn_color = COLOR_HUD_BUTTON_HOVER if is_selected else COLOR_HUD_BUTTON
            pygame.draw.rect(surface, btn_color, btn_rect, border_radius=6)
            pygame.draw.rect(surface, border_color, btn_rect, width=1, border_radius=6)

            btn_txt_color = COLOR_TEXT if not item.consumed else COLOR_TEXT_MUTED
            btn_txt = self._font_bold.render('USAR ITEM', True, btn_txt_color)
            surface.blit(btn_txt, btn_txt.get_rect(center=btn_rect.center))

        # Rodapé com feedback da última tentativa de uso ou dica de controles.
        footer_y = panel.bottom - 38
        if self.status_message:
            msg_color = COLOR_ERROR if self.status_is_error else COLOR_SUCCESS
            msg_surf = self._font_bold.render(self.status_message, True, msg_color)
            surface.blit(msg_surf, (panel.x + 35, footer_y))
        else:
            hint = 'Use 1-3/Setas + Enter ou Clique no Mouse | Tecla I ou ESC para fechar'
            surface.blit(
                self._font_small.render(hint, True, COLOR_TEXT_MUTED), (panel.x + 35, footer_y)
            )

    def _handle_click(
        self,
        pos: tuple[int, int],
        items: list[Item],
        engine: TrucoEffectHooks | None,
        allow_items: bool,
        context: EffectContext | None = None,
    ) -> bool:
        """Verifica cliques no botão fechar, nos cards e nos botões de ativação."""
        panel = self._panel_rect(*self._last_surface_size)

        # Fecha o modal se o clique foi no botão X.
        if self._close_button_rect(panel).collidepoint(pos):
            self.close()
            return True

        # Verifica se o clique atingiu o botão de uso ou a área do card.
        for i in range(min(len(items), 3)):
            card_rect, btn_rect = self._card_rects(panel, i)
            if btn_rect.collidepoint(pos):
                self.selected_index = i
                self._activate_item(items[i], engine, allow_items, context)
                return True
            if card_rect.collidepoint(pos):
                self.selected_index = i
                return True

        return True
