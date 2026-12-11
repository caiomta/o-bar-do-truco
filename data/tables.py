"""Catálogo de configuração das mesas preliminares e do desafio final."""

from __future__ import annotations

from dataclasses import dataclass

from core.truco.bots import BotArchetype, BotRole, BotState
from core.truco.states import PlayerState, SeatPosition, TeamId


@dataclass(frozen=True)
class TableConfig:
    """Define os participantes, perfis de IA, falas e recompensa de uma mesa."""

    table_id: str
    table_number: int | None
    title: str
    partner_id: str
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
    partner_archetype: BotArchetype = BotArchetype.CALCULATING
    partner_drunk: float = 0.0
    rival_1_archetype: BotArchetype = BotArchetype.CALCULATING
    rival_1_drunk: float = 0.0
    rival_2_archetype: BotArchetype = BotArchetype.CALCULATING
    rival_2_drunk: float = 0.0


TABLE_CONFIGS: dict[str, TableConfig] = {
    # Mesa 1: introdução com rival dramático/impulsivo e parceira serena de leitura
    'mesa_1': TableConfig(
        table_id='mesa_1',
        table_number=1,
        title='Mesa 1 - Zé Vinicius & Natalia',
        partner_id='fernanda',
        partner_name='Fernanda',
        partner_bluff=0.15,
        partner_speeches=(
            'Calma, Gartô! Olha o meu sinal.',
            'Se eu piscar, é manilha. Se eu sorrir, também!',
        ),
        rival_1_id='ze_vinicius',
        rival_1_name='Zé Vinicius',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.35,
        rival_1_speeches=(
            'TRUCO! Se não aceitar, eu desmaio aqui mesmo!',
            'O zap nunca me abandona nessa mesa!',
        ),
        rival_2_id='natalia',
        rival_2_name='Natalia',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.45,
        rival_2_speeches=(
            'Essa carta combina com meu look, vai ela!',
            'Meu gato joga melhor que vocês dois!',
        ),
        reward_item_id='xray_glasses',
        partner_archetype=BotArchetype.CALCULATING,
        partner_drunk=0.0,
        rival_1_archetype=BotArchetype.AGGRESSIVE,
        rival_1_drunk=0.15,
        rival_2_archetype=BotArchetype.CHAOTIC,
        rival_2_drunk=0.1,
    ),
    # Mesa 2: leitura clínica de blefes com parceiro apostador e rival descontraidamente arriscado
    'mesa_2': TableConfig(
        table_id='mesa_2',
        table_number=2,
        title='Mesa 2 - Williana & Lucas',
        partner_id='darby',
        partner_name="D'Arby Apostador",
        partner_bluff=0.25,
        partner_speeches=(
            'Os dedos nunca mentem, Gartô!',
            'Aposto minha alma nessa mão... só a cerveja!',
        ),
        rival_1_id='williana',
        rival_1_name='Williana',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.4,
        rival_1_speeches=(
            'Medindo sua pressão... isso é blefe, Gartô!',
            'Respira fundo, esse truco vai doer um pouquinho!',
        ),
        rival_2_id='lucas',
        rival_2_name='Lucas',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.5,
        rival_2_speeches=(
            'Truco é igual futevôlei: tudo no toque!',
            'Truco! De boa, sem pressão... mas truco!',
        ),
        reward_item_id='house_cachaca',
        partner_archetype=BotArchetype.CALCULATING,
        partner_drunk=0.1,
        rival_1_archetype=BotArchetype.CALCULATING,
        rival_1_drunk=0.05,
        rival_2_archetype=BotArchetype.CHAOTIC,
        rival_2_drunk=0.35,
    ),
    # Mesa 3: veteranos da cultura pop combinando blefe teimoso e leitura etílica
    'mesa_3': TableConfig(
        table_id='mesa_3',
        table_number=3,
        title='Mesa 3 - Seu Madrugada & Tirion',
        partner_id='tsuneide',
        partner_name='Tsuneide',
        partner_bluff=0.3,
        partner_speeches=(
            'Pede seis, Gartô! Eu quase nunca perco!',
            'Hoje é dia de recuperar a última aposta!',
        ),
        rival_1_id='seu_madrugada',
        rival_1_name='Seu Madrugada',
        rival_1_role=BotRole.OPPONENT,
        rival_1_bluff=0.55,
        rival_1_speeches=(
            'Quatorze meses de fiado, mas truco eu pago na hora!',
            'Só não peço seis porque ninguém pediu ainda!',
        ),
        rival_2_id='tirion',
        rival_2_name='Tirion Lannistrago',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.5,
        rival_2_speeches=(
            'Eu bebo e sei das cartas!',
            'Um Lannistrago sempre paga suas dívidas!',
        ),
        reward_item_id='marked_deck',
        partner_archetype=BotArchetype.AGGRESSIVE,
        partner_drunk=0.15,
        rival_1_archetype=BotArchetype.AGGRESSIVE,
        rival_1_drunk=0.25,
        rival_2_archetype=BotArchetype.CALCULATING,
        rival_2_drunk=0.55,
    ),
    # Desafio final: Sr. Ovudo Dumpty como Boss ao lado do caos imprevisível do Deadpinga
    'boss_ovudo': TableConfig(
        table_id='boss_ovudo',
        table_number=None,
        title='Desafio Final - Sr. Ovudo Dumpty',
        partner_id='caio',
        partner_name='Caio',
        partner_bluff=0.25,
        partner_speeches=(
            'Meta da sprint: zerar a comanda do Gartô!',
            "Can't stop! Truco, seis, nove nessa mão!",
        ),
        rival_1_id='ovudo',
        rival_1_name='Sr. Ovudo Dumpty',
        rival_1_role=BotRole.BOSS,
        rival_1_bluff=0.65,
        rival_1_speeches=(
            'Ganhe e eu rasgo a comanda. Perca e eu emolduro!',
            'Cinco mil reais, Gartô. Vai encarar o Ovudo?',
        ),
        rival_2_id='deadpinga',
        rival_2_name='Deadpinga',
        rival_2_role=BotRole.OPPONENT,
        rival_2_bluff=0.6,
        rival_2_speeches=(
            'Oi, jogador! Torce pra mim nessa mão, vai!',
            'Peço seis, nove, doze e um filme solo!',
        ),
        is_boss=True,
        reward_item_id=None,
        partner_archetype=BotArchetype.CALCULATING,
        partner_drunk=0.0,
        rival_1_archetype=BotArchetype.BOSS,
        rival_1_drunk=0.0,
        rival_2_archetype=BotArchetype.CHAOTIC,
        rival_2_drunk=0.65,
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
    # Valida a existência da mesa antes de retornar sua configuração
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

    # Posiciona humano (baixo), rival 1 (direita), parceiro (topo) e rival 2 (esquerda)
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
                archetype=config.rival_1_archetype,
                drunk_level=config.rival_1_drunk,
            ),
        ),
        PlayerState(
            player_id=config.partner_id,
            name=config.partner_name,
            team=TeamId.TEAM_A,
            seat=SeatPosition.TOP,
            is_human=False,
            bot_state=BotState(
                player_id=config.partner_id,
                role=BotRole.PARTNER,
                bluff_tendency=config.partner_bluff,
                speech_pool=config.partner_speeches,
                archetype=config.partner_archetype,
                drunk_level=config.partner_drunk,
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
                archetype=config.rival_2_archetype,
                drunk_level=config.rival_2_drunk,
            ),
        ),
    )
