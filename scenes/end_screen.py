"""Telas de vitória e derrota exibidas depois das cutscenes finais."""

from __future__ import annotations

from scenes.main_menu import OptionsScene
from scenes.manager import SceneContext, SceneState


class EndScreenScene(OptionsScene):
    """Tela final de vitória ou derrota, com Jogar Novamente e Voltar ao Menu."""

    def on_enter(self, context: SceneContext | None = None) -> None:
        """Monta o texto conforme o estado atual (`VICTORY` ou `DEFEAT`).

        Args:
            context: Dados opcionais da transição (não utilizados).
        """
        super().on_enter(context)
        if self.manager.current_state is SceneState.VICTORY:
            self.title = 'Vitória'
            self.lines = ('O Perdão Limpo - Dívida de R$ 5.000 perdoada!',)
        else:
            self.title = 'Derrota'
            self.lines = ('O Cafajeste de Quinta Categoria - Fim da Linha no Balcão',)
        self.options = (
            ('Jogar Novamente', self.start_campaign),
            ('Voltar ao Menu Inicial', self._return_to_menu),
        )

    def _return_to_menu(self) -> None:
        """Volta para o menu inicial."""
        self.manager.change_scene(SceneState.MAIN_MENU)
