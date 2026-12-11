"""Overlay modal do inventário de coletáveis e itens especiais."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from core.inventory import EffectContext, EffectResult, TrucoEffectHooks
from data.items import PRELIMINARY_TABLES, EffectType, Item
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


def _wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Quebra um texto em múltiplas linhas respeitando a largura máxima em pixels."""
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current_line = words[0]

    for word in words[1:]:
        candidate = f'{current_line} {word}'
        if font.size(candidate)[0] <= max_width:
            current_line = candidate
        else:
            lines.append(current_line)
            current_line = word

    lines.append(current_line)
    return lines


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

        # Controle visual do modal, cache do fundo, índice selecionado e último resultado.
        self.is_open: bool = False
        self.selected_index: int = -1
        self.status_message: str = ''
        self.status_is_error: bool = False
        self.last_effect_result: EffectResult | None = None
        self._last_surface_size: tuple[int, int] = (1280, 720)
        self._backdrop: pygame.Surface | None = None
        self._backdrop_size: tuple[int, int] = (0, 0)

    def _items_by_table(self) -> dict[int, Item]:
        """Mapeia os itens coletados pelo número da mesa preliminar de origem."""
        return {item.source_table: item for item in self.game_state.inventory.list_items()}

    def _normalize_selection(self, items_by_table: dict[int, Item]) -> list[int]:
        """Garante que selected_index aponte para um slot coletado ou -1 se vazio."""
        collected_slots = [
            idx for idx, table_num in enumerate(PRELIMINARY_TABLES) if table_num in items_by_table
        ]
        if not collected_slots:
            self.selected_index = -1
        elif self.selected_index not in collected_slots:
            self.selected_index = collected_slots[0]
        return collected_slots

    def pop_effect_result(self) -> EffectResult | None:
        """Retorna e limpa o resultado da última tentativa de ativação de item."""
        result = self.last_effect_result
        self.last_effect_result = None
        return result

    def toggle(self) -> None:
        """Abre ou fecha o overlay e limpa avisos antigos."""
        if self.is_open:
            self.close()
        else:
            self.open()

    def open(self) -> None:
        """Abre o overlay do inventário e normaliza a seleção atual."""
        self.is_open = True
        self.status_message = ''
        self.last_effect_result = None
        self._normalize_selection(self._items_by_table())

    def close(self) -> None:
        """Fecha o overlay do inventário."""
        self.is_open = False
        self.status_message = ''
        self.last_effect_result = None

    def handle_event(
        self,
        event: pygame.event.Event,
        engine: TrucoEffectHooks | None = None,
        allow_items: bool = False,
        context: EffectContext | None = None,
    ) -> bool:
        """Processa atalhos de teclado e cliques do mouse enquanto o modal está aberto."""
        self.last_effect_result = None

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

        items_by_table = self._items_by_table()
        collected_slots = self._normalize_selection(items_by_table)

        if event.type == pygame.KEYDOWN:
            # Move a seleção para o card coletado anterior.
            if event.key in (pygame.K_UP, pygame.K_LEFT, pygame.K_w, pygame.K_a):
                if collected_slots:
                    pos = collected_slots.index(self.selected_index)
                    self.selected_index = collected_slots[(pos - 1) % len(collected_slots)]
                    self.status_message = ''
                return True

            # Move a seleção para o próximo card coletado.
            if event.key in (pygame.K_DOWN, pygame.K_RIGHT, pygame.K_s, pygame.K_d):
                if collected_slots:
                    pos = collected_slots.index(self.selected_index)
                    self.selected_index = collected_slots[(pos + 1) % len(collected_slots)]
                    self.status_message = ''
                return True

            # Atalhos diretos 1, 2 e 3 correspondem às mesas preliminares 1, 2 e 3.
            number_keys = {
                pygame.K_1: 0,
                pygame.K_KP1: 0,
                pygame.K_2: 1,
                pygame.K_KP2: 1,
                pygame.K_3: 2,
                pygame.K_KP3: 2,
            }
            if event.key in number_keys:
                target_slot = number_keys[event.key]
                if target_slot in collected_slots:
                    self.selected_index = target_slot
                    self.status_message = ''
                return True

            # Enter ou Espaço tenta ativar o item selecionado.
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if 0 <= self.selected_index < len(PRELIMINARY_TABLES):
                    table_num = PRELIMINARY_TABLES[self.selected_index]
                    item = items_by_table.get(table_num)
                    if item is not None:
                        self._activate_item(item, engine, allow_items, context)
                return True

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self._handle_click(event.pos, items_by_table, engine, allow_items, context)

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
        if not allow_items:
            self.status_message = 'Guarde seus superpoderes para a mesa final do Sr. Ovudo Dumpty!'
            self.status_is_error = True
            return

        if item.consumed:
            self.status_message = f'O item {item.name} já foi consumido!'
            self.status_is_error = True
            return

        if engine is None:
            self.status_message = 'Motor de jogo indisponível no momento.'
            self.status_is_error = True
            return

        result = self.game_state.inventory.use_item(item.id, engine, context)
        self.last_effect_result = result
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

        # Reutiliza a superfície escura do backdrop enquanto a resolução não mudar.
        if self._backdrop is None or self._backdrop_size != (width, height):
            backdrop = pygame.Surface((width, height), pygame.SRCALPHA)
            backdrop.fill((0, 0, 0, 180))
            self._backdrop = backdrop
            self._backdrop_size = (width, height)
        surface.blit(self._backdrop, (0, 0))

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
        total_tables = len(PRELIMINARY_TABLES)
        summary = self.game_state.inventory.summary()
        coins_text = (
            f'Moedas: {self.game_state.coins}/{total_tables}   |   '
            f'Coletados: {summary["collected"]}/{summary["capacity"]} '
            f'(Disponíveis: {summary["available"]})'
        )
        coins_surf = self._font_bold.render(coins_text, True, COLOR_TEXT_HIGHLIGHT)
        surface.blit(coins_surf, (panel.x + 30, header_y + 10))

        # Desenha os ícones das moedas das mesas já derrotadas.
        for idx, table_num in enumerate(PRELIMINARY_TABLES):
            if self.game_state.is_table_defeated(table_num):
                coin_icon = self.assets.item_icon(COIN_BY_TABLE[table_num], size=(24, 24))
                surface.blit(coin_icon, (panel.right - 115 + idx * 28, header_y + 7))

        # Contagem de itens coletados separados por tipo de efeito.
        items_by_table = self._items_by_table()
        self._normalize_selection(items_by_table)

        counts = {
            EffectType.REVEAL_CARD: 0,
            EffectType.CANCEL_TRUCO: 0,
            EffectType.SWAP_VIRA: 0,
        }
        for item in items_by_table.values():
            if item.effect_type in counts:
                counts[item.effect_type] += 1

        types_text = (
            f'Por tipo — Revelação de Carta: {counts[EffectType.REVEAL_CARD]}/1  |  '
            f'Anulação de Truco: {counts[EffectType.CANCEL_TRUCO]}/1  |  '
            f'Troca de Vira: {counts[EffectType.SWAP_VIRA]}/1'
        )
        types_surf = self._font_small.render(types_text, True, COLOR_TEXT_MUTED)
        surface.blit(types_surf, (panel.x + 30, header_y + 36))

        # Renderiza os slots fixos correspondentes às mesas preliminares (1, 2 e 3).
        for i, table_num in enumerate(PRELIMINARY_TABLES):
            card_rect, btn_rect = self._card_rects(panel, i)
            item = items_by_table.get(table_num)
            is_selected = item is not None and i == self.selected_index
            border_color = COLOR_TEXT_HIGHLIGHT if is_selected else COLOR_HUD_BORDER

            pygame.draw.rect(surface, COLOR_PLACEHOLDER_BG, card_rect, border_radius=8)
            pygame.draw.rect(
                surface, border_color, card_rect, width=3 if is_selected else 1, border_radius=8
            )

            # Slot vazio quando o jogador ainda não venceu a mesa correspondente.
            if item is None:
                empty_title = self._font_bold.render(
                    f'Slot Mesa {table_num}', True, COLOR_TEXT_MUTED
                )
                surface.blit(empty_title, (card_rect.x + 12, card_rect.y + 20))
                empty_msg = self._font_small.render('Item não coletado', True, COLOR_TEXT_MUTED)
                surface.blit(empty_msg, (card_rect.x + 12, card_rect.y + 48))
                continue

            # Cabeçalho, ícone e status (disponível ou consumido) do item.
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
            for line in _wrap_text(item.description, self._font_small, CARD_W - 24):
                surface.blit(
                    self._font_small.render(line, True, COLOR_TEXT_MUTED),
                    (card_rect.x + 12, desc_y),
                )
                desc_y += self._font_small.get_linesize()

            # Botão de ativação na base do card.
            btn_color = COLOR_HUD_BUTTON_HOVER if is_selected else COLOR_HUD_BUTTON
            pygame.draw.rect(surface, btn_color, btn_rect, border_radius=6)
            pygame.draw.rect(surface, border_color, btn_rect, width=1, border_radius=6)

            btn_label = 'CONSUMIDO' if item.consumed else 'USAR ITEM'
            btn_txt_color = COLOR_TEXT_MUTED if item.consumed else COLOR_TEXT
            btn_txt = self._font_bold.render(btn_label, True, btn_txt_color)
            surface.blit(btn_txt, btn_txt.get_rect(center=btn_rect.center))

        # Rodapé com feedback da última tentativa de uso (quebrado em até 2 linhas) ou dica.
        footer_y = panel.bottom - 52
        if self.status_message:
            msg_color = COLOR_ERROR if self.status_is_error else COLOR_SUCCESS
            wrapped_lines = _wrap_text(self.status_message, self._font_small, PANEL_W - 70)
            for line_idx, line in enumerate(wrapped_lines[:2]):
                msg_surf = self._font_small.render(line, True, msg_color)
                surface.blit(msg_surf, (panel.x + 35, footer_y + line_idx * 18))
        else:
            hint = 'Use 1-3/Setas + Enter ou Clique no Mouse | Tecla I ou ESC para fechar'
            surface.blit(
                self._font_small.render(hint, True, COLOR_TEXT_MUTED),
                (panel.x + 35, footer_y + 10),
            )

    def _handle_click(
        self,
        pos: tuple[int, int],
        items_by_table: dict[int, Item],
        engine: TrucoEffectHooks | None,
        allow_items: bool,
        context: EffectContext | None = None,
    ) -> bool:
        """Verifica cliques no botão fechar, nos cards coletados e nos botões de ativação."""
        panel = self._panel_rect(*self._last_surface_size)

        if self._close_button_rect(panel).collidepoint(pos):
            self.close()
            return True

        for i, table_num in enumerate(PRELIMINARY_TABLES):
            item = items_by_table.get(table_num)
            if item is None:
                continue
            card_rect, btn_rect = self._card_rects(panel, i)
            if btn_rect.collidepoint(pos):
                self.selected_index = i
                self._activate_item(item, engine, allow_items, context)
                return True
            if card_rect.collidepoint(pos):
                if self.selected_index != i:
                    self.selected_index = i
                    self.status_message = ''
                return True

        return True
