import unittest

from core.scene_manager import SceneState
from data.dialogues.dialogue_loader import load_dialogue
from scenes.bar_map import TABLE_DIALOGUES
from ui.pixel_art import PORTRAIT_EXPRESSIONS, PORTRAITS

# elenco de cada mesa: (aliado do Bartô, adversários)
ELENCO = {
    'mesa_1': ('fernanda', {'ze_vinicius', 'natalia'}),
    'mesa_2': ('darby', {'williana', 'lucas'}),
    'mesa_3': ('tsuneide', {'seu_madrugada', 'tirion'}),
    'desafio_final': ('caio', {'ovudo', 'deadpinga'}),
}


class DialogosDasMesasTests(unittest.TestCase):
    def test_cada_mesa_do_mapa_tem_roteiro_de_apresentacao(self):
        self.assertEqual(set(TABLE_DIALOGUES.values()), set(ELENCO))

    def test_apresentacao_segue_para_o_truco_com_os_quatro_jogadores(self):
        for dialogue_id, (aliado, adversarios) in ELENCO.items():
            with self.subTest(dialogue_id=dialogue_id):
                script = load_dialogue(dialogue_id)
                self.assertEqual(script.next_scene, SceneState.TRUCO.value)
                retratos = {line.portrait for line in script.lines}
                self.assertEqual(retratos, {'barto', aliado} | adversarios)

    def test_vitoria_e_derrota_voltam_ao_mapa(self):
        for dialogue_id in ELENCO:
            for resultado in ('vitoria', 'derrota'):
                with self.subTest(dialogue_id=dialogue_id, resultado=resultado):
                    script = load_dialogue(f'{dialogue_id}_{resultado}')
                    self.assertEqual(script.next_scene, SceneState.BAR_MAP.value)

    def test_retratos_e_expressoes_existem(self):
        for dialogue_id in ELENCO:
            for sufixo in ('', '_vitoria', '_derrota'):
                for line in load_dialogue(dialogue_id + sufixo).lines:
                    with self.subTest(dialogue_id=dialogue_id + sufixo, fala=line.text):
                        self.assertIn(line.portrait, PORTRAITS)
                        if line.expression is not None:
                            self.assertIn(
                                line.expression, PORTRAIT_EXPRESSIONS.get(line.portrait, {})
                            )


if __name__ == '__main__':
    unittest.main()
