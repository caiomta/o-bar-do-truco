"""Catálogo de configuração das mesas preliminares e do desafio final."""

from __future__ import annotations

from dataclasses import dataclass

from core.truco.bots import BotRole, BotState
from core.truco.states import PlayerState, SeatPosition, TeamId


@dataclass(frozen=True)
class TableConfig:
    """Define os participantes, falas e recompensa de uma mesa de truco."""

    table_id: str
    table_number: int | None
    title: str
    partner_name: str
    partner_bluff: float
    partner_speeches: tuple[str, ...]
    rival_1_id: str
    rival_1_name: str
    rival_1_role: BotRole
    rival_1_bluff: float
    rival_1_speeches: tuple[str, ...]
    rival_2_id: str
    rival_2_name: str
    rival_2_role: BotRole
    rival_2_bluff: float
    rival_2_speeches: tuple[str, ...]
    is_boss: bool = False
    reward_item_id: str | None = None


TABLE_CONFIGS: dict[str, TableConfig] = {
    'mesa_1': TableConfig(
        table_id='mesa_1',
        table_number=1,
        title='Mesa 1 - Zé da Mesa & Chico Blefe',
        partner_name='Parceiro',
        partner_bluff=0.15,
        partner_speeches=('Confia no parceiro!', 'Deixa comigo!'),
        rival_1_id='rival_1',
        rival_1_name='Zé da Mesa',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.35,
        rival_1_speeches=('Truco, marreco!', 'Quero ver cobrir essa!'),
        rival_2_id='rival_2',
        rival_2_name='Chico Blefe',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.6,
        rival_2_speeches=('Essa rodada já é nossa!', 'Pode mandar que eu aceito!'),
        reward_item_id='xray_glasses',
    ),
    'mesa_2': TableConfig(
        table_id='mesa_2',
        table_number=2,
        title='Mesa 2 - Bêbados do Balcão',
        partner_name='Parceiro',
        partner_bluff=0.2,
        partner_speeches=('Tô sentindo o zap vindo!', 'Segura a onda!'),
        rival_1_id='rival_1',
        rival_1_name='Tico Pinga',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.45,
        rival_1_speeches=('Bateu sede, pede seis!', 'Essa aí eu pago dobrado!'),
        rival_2_id='rival_2',
        rival_2_name='Dona Lúcia',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.25,
        rival_2_speeches=('Aqui não passa nada!', 'Truco na sua cara!'),
        reward_item_id='house_cachaca',
    ),
    'mesa_3': TableConfig(
        table_id='mesa_3',
        table_number=3,
        title='Mesa 3 - Veteranos da Sinuca',
        partner_name='Parceiro',
        partner_bluff=0.25,
        partner_speeches=('Manda o sinal que eu respondo!', 'Joga firme, Gartô!'),
        rival_1_id='rival_1',
        rival_1_name='Seu Valdir',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.5,
        rival_1_speeches=('Já ganhei dívida maior!', 'Sobe pra nove se tiver coragem!'),
        rival_2_id='rival_2',
        rival_2_name='Mané Copas',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.4,
        rival_2_speeches=('Copas tá na manga!', 'Vai correr agora?'),
        reward_item_id='marked_deck',
    ),
    'boss_ovudo': TableConfig(
        table_id='boss_ovudo',
        table_number=None,
        title='Desafio Final - Sr. Ovudo Dumpty',
        partner_name='Parceiro',
        partner_bluff=0.2,
        partner_speeches=('É tudo ou nada pela dívida!', 'Vamos quebrar a casca dele!'),
        rival_1_id='ovudo_dumpty',
        rival_1_name='Sr. Ovudo Dumpty',
        rival_1_role=BotRole.BOSS,
        rival_1_bluff=0.65,
        rival_1_speeches=(
            'A dívida é minha, o bar é meu e o truco também!',
            'Vai encarar um ovo cascudo, Gartô?',
        ),
        rival_2_id='capanga_ovudo',
        rival_2_name='Garçom Cascudo',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.45,
        rival_2_speeches=('Aqui o patrão nunca perde!', 'Pede doze logo!'),
        is_boss=True,
        reward_item_id=None,
    ),
}


def get_table_config(table_id: str) -> TableConfig:
    """Retorna a configuração de uma mesa pelo identificador do mapa.

    Args:
        table_id: Identificador da mesa (`mesa_1`, `mesa_2`, `mesa_3` ou `boss_ovudo`).

    Returns:
        Instância de `TableConfig` correspondente.

    Raises:
        ValueError: Se `table_id` não existir no catálogo de mesas.
    """
    config = TABLE_CONFIGS.get(table_id)
    if config is None:
        raise ValueError(f'Mesa desconhecida: {table_id}')
    return config


def build_table_players(table_id: str = 'mesa_1') -> tuple[PlayerState, ...]:
    """Monta os quatro jogadores da mesa 2v2 em sentido anti-horário.

    Args:
        table_id: Identificador da mesa no catálogo `TABLE_CONFIGS`.

    Returns:
        Tupla ordenada com os quatro `PlayerState` da partida.
    """
    config = get_table_config(table_id)
    return (
        PlayerState(
            player_id='garto',
            name='Gartô',
            team=TeamId.TEAM_A,
            seat=SeatPosition.BOTTOM,
            is_human=True,
            bot_state=None,
        ),
        PlayerState(
            player_id=config.rival_1_id,
            name=config.rival_1_name,
            team=TeamId.TEAM_B,
            seat=SeatPosition.RIGHT,
            is_human=False,
            bot_state=BotState(
                player_id=config.rival_1_id,
                role=config.rival_1_role,
                bluff_tendency=config.rival_1_bluff,
                speech_pool=config.rival_1_speeches,
            ),
        ),
        PlayerState(
            player_id='partner',
            name=config.partner_name,
            team=TeamId.TEAM_A,
            seat=SeatPosition.TOP,
            is_human=False,
            bot_state=BotState(
                player_id='partner',
                role=BotRole.PARTNER,
                bluff_tendency=config.partner_bluff,
                speech_pool=config.partner_speeches,
            ),
        ),
        PlayerState(
            player_id=config.rival_2_id,
            name=config.rival_2_name,
            team=TeamId.TEAM_B,
            seat=SeatPosition.LEFT,
            is_human=False,
            bot_state=BotState(
                player_id=config.rival_2_id,
                role=config.rival_2_role,
                bluff_tendency=config.rival_2_bluff,
                speech_pool=config.rival_2_speeches,
            ),
        ),
    )
