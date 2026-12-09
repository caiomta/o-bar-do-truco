"""telas de vitória e derrota exibidas depois das cutscenes finais."""

from __future__ import annotations

from scenes.main_menu import OptionsScene
from scenes.manager import SceneContext, SceneState


class EndScreenScene(OptionsScene):


    def on_enter(self, context: SceneContext | None = None) -> None:


        super().on_enter(context)
        if self.manager.current_state is SceneState.VICTORY:
            self.title = 'Vitória'
            self.lines = ('O Perdão Limpo - Dívida de R$ 5.000 Rasgada!',)

        else:
            self.title = 'Derrota'
            self.lines = ('O Cafajeste de Quinta Categoria - Fim da Linha no Balcão',)
        self.options = (('Jogar Novamente', self.start_campaign), ('Voltar ao Menu Inicial', self._return_to_menu),)

    def _return_to_menu(self) -> None:
        self.manager.change_scene(SceneState.MAIN_MENU)
