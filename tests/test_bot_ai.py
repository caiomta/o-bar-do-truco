"""Testes unitários e de integração da IA dos bots e comportamento do Boss."""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from core.truco.bot_policy import TrucoBotPolicy
from core.truco.bots import (
    BotActionType,
    BotArchetype,
    BotDecision,
    BotRole,
    BotState,
    PartnerSignal,
)
from core.truco.cards import Card, CardRank, CardSuit
from core.truco.paulista_engine import PaulistaTrucoEngine
from core.truco.rules import get_card_strength
from core.truco.states import (
    WINNING_SCORE,
    MatchPhase,
    PlayerState,
    SeatPosition,
    TeamId,
    TeamScores,
)
from data.tables import build_table_players


def _make_bot_only_players(
    rival_1_role: BotRole = BotRole.OPPONENT,
    rival_1_archetype: BotArchetype = BotArchetype.CALCULATING,
    rival_1_drunk: float = 0.0,
    rival_2_archetype: BotArchetype = BotArchetype.AGGRESSIVE,
    rival_2_drunk: float = 0.0,
) -> tuple[PlayerState, ...]:
    """Monta uma mesa 2v2 apenas com bots para simulação autônoma completa."""
    return (
        PlayerState(
            player_id='hero_bot',
            name='Bot Herói',
            team=TeamId.TEAM_A,
            seat=SeatPosition.BOTTOM,
            is_human=False,
            bot_state=BotState(
                player_id='hero_bot',
                role=BotRole.PARTNER,
                bluff_tendency=0.25,
                speech_pool=('Vamos nessa!', 'Segura essa!'),
                archetype=BotArchetype.CALCULATING,
            ),
        ),
        PlayerState(
            player_id='rival_1',
            name='Rival 1',
            team=TeamId.TEAM_B,
            seat=SeatPosition.RIGHT,
            is_human=False,
            bot_state=BotState(
                player_id='rival_1',
                role=rival_1_role,
                bluff_tendency=0.55,
                speech_pool=('Truco!', 'Essa eu pago!'),
                archetype=rival_1_archetype,
                drunk_level=rival_1_drunk,
            ),
        ),
        PlayerState(
            player_id='partner',
            name='Parceiro',
            team=TeamId.TEAM_A,
            seat=SeatPosition.TOP,
            is_human=False,
            bot_state=BotState(
                player_id='partner',
                role=BotRole.PARTNER,
                bluff_tendency=0.2,
                speech_pool=('Confia!', 'Tô contigo!'),
                archetype=BotArchetype.CALCULATING,
            ),
        ),
        PlayerState(
            player_id='rival_2',
            name='Rival 2',
            team=TeamId.TEAM_B,
            seat=SeatPosition.LEFT,
            is_human=False,
            bot_state=BotState(
                player_id='rival_2',
                role=BotRole.OPPONENT,
                bluff_tendency=0.45,
                speech_pool=('Bora!', 'Sobe pra seis!'),
                archetype=rival_2_archetype,
                drunk_level=rival_2_drunk,
            ),
        ),
    )


def _build_hands_for_manilha(
    manilha_rank: CardRank,
) -> tuple[tuple[Card, ...], tuple[Card, ...]]:
    """Cria uma mão fraca e uma mão com manilha compatíveis com o vira atual."""
    low_ranks = [
        rank
        for rank in (CardRank.FOUR, CardRank.FIVE, CardRank.SIX, CardRank.SEVEN)
        if rank is not manilha_rank
    ]
    weak_hand = (
        Card(rank=low_ranks[0], suit=CardSuit.CLUBS),
        Card(rank=low_ranks[1], suit=CardSuit.DIAMONDS),
        Card(rank=low_ranks[2], suit=CardSuit.SPADES),
    )
    manilha_hand = (
        Card(rank=manilha_rank, suit=CardSuit.CLUBS),
        weak_hand[0],
        weak_hand[1],
    )
    return weak_hand, manilha_hand


def test_bot_state_and_decision_validation() -> None:
    """Valida invariantes de blefe, embriaguez e índice de carta nos contratos."""
    # Rejeita tendência de blefe fora do intervalo [0.0, 1.0]
    with pytest.raises(ValueError, match='bluff_tendency'):
        BotState(player_id='b1', role=BotRole.OPPONENT, bluff_tendency=1.2)

    # Rejeita nível de embriaguez fora do intervalo [0.0, 1.0]
    with pytest.raises(ValueError, match='drunk_level'):
        BotState(player_id='b1', role=BotRole.OPPONENT, drunk_level=-0.1)

    # Exige índice não-negativo quando a decisão é jogar carta
    with pytest.raises(ValueError, match='card_index'):
        BotDecision(action=BotActionType.PLAY_CARD, card_index=None)


def test_tables_catalog_populates_archetypes_and_drunk_levels() -> None:
    """Garante que o catálogo de mesas configura arquétipos, embriaguez e Boss."""
    # Mesa 2 deve trazer oponente caótico com alto nível de embriaguez
    mesa_2_players = build_table_players('mesa_2')
    tico = next(player for player in mesa_2_players if player.player_id == 'rival_1')
    assert tico.bot_state is not None
    assert tico.bot_state.archetype is BotArchetype.CHAOTIC
    assert tico.bot_state.drunk_level >= 0.7

    # Desafio final deve configurar Sr. Ovudo Dumpty como Boss
    boss_players = build_table_players('boss_ovudo')
    ovudo = next(player for player in boss_players if player.player_id == 'ovudo_dumpty')
    assert ovudo.bot_state is not None
    assert ovudo.bot_state.role is BotRole.BOSS
    assert ovudo.bot_state.archetype is BotArchetype.BOSS


def test_aggressive_bot_requests_truco_and_emits_tell() -> None:
    """Verifica se o arquétipo agressivo pede truco na 1ª vaza e registra tique."""
    players = _make_bot_only_players(
        rival_1_archetype=BotArchetype.AGGRESSIVE,
    )
    policy = TrucoBotPolicy(rng=random.Random(42))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    # Hero joga a primeira carta para passar o turno diretamente ao rival_1
    assert engine.get_state().current_turn_player_id == 'hero_bot'
    engine.play_card('hero_bot', 0)
    assert engine.get_state().current_turn_player_id == 'rival_1'

    # Rival 1 (agressivo) pede truco e emite tique comportamental
    engine.step_bot_turn()
    state = engine.get_state()
    rival_1 = state.get_player('rival_1')
    assert state.phase is MatchPhase.AWAITING_TRUCO_RESPONSE
    assert rival_1.bot_state is not None
    assert rival_1.bot_state.tell is not None
    assert (
        rival_1.bot_state.last_speech is None
        or rival_1.bot_state.last_speech in rival_1.bot_state.speech_pool
    )


def test_calculating_bot_emits_nervous_tell_when_pressured() -> None:
    """Verifica se o bot calculista exibe tique nervoso ao responder um truco."""
    players = _make_bot_only_players(
        rival_1_archetype=BotArchetype.CALCULATING,
    )
    policy = TrucoBotPolicy(rng=random.Random(7))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    # Dupla A pede truco para pressionar a dupla B (rival_1 calculista)
    engine.request_truco('hero_bot')
    engine.step_bot_turn()

    rival_1 = engine.get_state().get_player('rival_1')
    assert rival_1.bot_state is not None
    assert rival_1.bot_state.tell is not None
    assert (
        rival_1.bot_state.last_speech is None
        or rival_1.bot_state.last_speech in rival_1.bot_state.speech_pool
    )


def test_chaotic_bot_emits_drunk_tell_with_high_drunk_level() -> None:
    """Verifica se o bot caótico embriagado emite tique etílico ao agir."""
    players = _make_bot_only_players(
        rival_1_archetype=BotArchetype.CHAOTIC,
        rival_1_drunk=0.9,
    )
    policy = TrucoBotPolicy(rng=random.Random(10))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    # Avança o turno inicial do hero_bot para chegar a vez do rival_1
    engine.step_bot_turn()
    assert engine.get_state().current_turn_player_id == 'rival_1'

    engine.step_bot_turn()
    rival_1 = engine.get_state().get_player('rival_1')
    assert rival_1.bot_state is not None
    assert rival_1.bot_state.tell is not None


def test_boss_hand_of_eleven_evaluates_combined_team_hand() -> None:
    """Verifica se o Boss considera a mão do parceiro na Mão de 11."""
    players = _make_bot_only_players(
        rival_1_role=BotRole.BOSS,
        rival_1_archetype=BotArchetype.BOSS,
    )
    policy = TrucoBotPolicy(rng=random.Random(3))
    engine = PaulistaTrucoEngine(
        players=players,
        initial_scores=TeamScores(team_a=6, team_b=11),
        auto_start=True,
        bot_policy=policy,
    )

    state = engine.get_state()
    assert state.phase is MatchPhase.AWAITING_HAND_OF_ELEVEN
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR

    # Monta mão fraca para o Boss e manilha para o parceiro da dupla B
    weak_hand, manilha_hand = _build_hands_for_manilha(manilha_rank)

    patched_players = tuple(
        replace(player, hand=weak_hand)
        if player.player_id == 'rival_1'
        else replace(player, hand=manilha_hand)
        if player.player_id == 'rival_2'
        else player
        for player in state.players
    )
    state_with_partner_manilha = replace(state, players=patched_players)
    rival_1_bot = state_with_partner_manilha.get_player('rival_1').bot_state
    assert rival_1_bot is not None

    # Com manilha no parceiro, o Boss aceita jogar a Mão de 11
    assert policy.decide_hand_of_eleven(state_with_partner_manilha, rival_1_bot) is True

    # Sem cartas fortes em nenhum dos dois integrantes da dupla B, o Boss corre
    patched_both_weak = tuple(
        replace(player, hand=weak_hand) if player.team is TeamId.TEAM_B else player
        for player in state.players
    )
    state_both_weak = replace(state, players=patched_both_weak)
    assert policy.decide_hand_of_eleven(state_both_weak, rival_1_bot) is False


def test_engine_auto_resolves_bot_hand_of_eleven_and_waits_for_human() -> None:
    """Garante resolução automática de Mão de 11 para bots e pausa para humano."""
    # Cenário 1: dupla B (apenas bots) com 11 pontos resolve automaticamente
    bot_players = _make_bot_only_players(
        rival_1_role=BotRole.BOSS,
        rival_1_archetype=BotArchetype.AGGRESSIVE,
    )
    bot_engine = PaulistaTrucoEngine(
        players=bot_players,
        initial_scores=TeamScores(team_a=4, team_b=11),
        auto_start=True,
        bot_policy=TrucoBotPolicy(rng=random.Random(1)),
    )
    assert bot_engine.get_state().phase is MatchPhase.AWAITING_HAND_OF_ELEVEN

    bot_engine.step_bot_turn()
    resolved_state = bot_engine.get_state()
    assert resolved_state.phase is not MatchPhase.AWAITING_HAND_OF_ELEVEN

    # Cenário 2: dupla A (com humano) com 11 pontos aguarda decisão do jogador
    human_players = build_table_players('mesa_1')
    human_engine = PaulistaTrucoEngine(
        players=human_players,
        initial_scores=TeamScores(team_a=11, team_b=5),
        auto_start=True,
    )
    assert human_engine.get_state().phase is MatchPhase.AWAITING_HAND_OF_ELEVEN

    human_engine.step_bot_turn()
    assert human_engine.get_state().phase is MatchPhase.AWAITING_HAND_OF_ELEVEN


def test_partner_bot_obeys_tactical_signals() -> None:
    """Verifica se o bot parceiro responde aos sinais táticos enviados pela dupla A."""
    players = build_table_players('mesa_1')
    policy = TrucoBotPolicy(rng=random.Random(99))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    # Envia sinal de que pode pedir truco e verifica se o parceiro solicita aumento
    engine.send_signal('garto', PartnerSignal.CAN_TRUCO)
    state = engine.get_state()
    partner = state.get_player('partner')
    assert partner.bot_state is not None

    decision = policy.decide(state, partner.bot_state)
    assert decision.action is BotActionType.REQUEST_TRUCO


def test_full_autonomous_match_finishes_without_deadlock() -> None:
    """Simula uma partida completa até 12 pontos entre bots sem travamentos."""
    players = _make_bot_only_players(
        rival_1_role=BotRole.BOSS,
        rival_1_archetype=BotArchetype.BOSS,
        rival_2_archetype=BotArchetype.CHAOTIC,
        rival_2_drunk=0.6,
    )
    policy = TrucoBotPolicy(rng=random.Random(2026))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    # Avança mão a mão até alguma dupla atingir a pontuação de vitória
    max_hands = 40
    for _ in range(max_hands):
        if engine.get_state().is_finished:
            break
        engine.run_bot_turns(max_steps=64)
        if not engine.get_state().is_finished:
            engine.start_hand()

    final_state = engine.get_state()
    assert final_state.is_finished
    assert final_state.phase is MatchPhase.MATCH_FINISHED
    assert final_state.winner_team in (TeamId.TEAM_A, TeamId.TEAM_B)
    assert final_state.scores.team_a >= WINNING_SCORE or final_state.scores.team_b >= WINNING_SCORE


def test_partner_bot_respects_win_first_and_hold_weak_signals() -> None:
    """Garante que o parceiro obedece aos sinais de forçar primeira e segurar carta."""
    players = build_table_players('mesa_1')
    policy = TrucoBotPolicy(rng=random.Random(12))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    state = engine.get_state()
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR
    weak_hand, manilha_hand = _build_hands_for_manilha(manilha_rank)
    mixed_hand = (weak_hand[0], weak_hand[1], manilha_hand[0])
    partner = state.get_player('partner')
    assert partner.bot_state is not None

    # Mantém truco já ativo pela dupla A para avaliar diretamente a escolha da carta
    active_bet = replace(
        state.round_state.bet,
        current_value=3,
        requester_team=TeamId.TEAM_A,
    )
    locked_round = replace(state.round_state, bet=active_bet)

    # Sinal WIN_FIRST: parceiro deve jogar a carta mais forte (manilha no índice 2)
    partner_win = replace(partner.bot_state, pending_signal=PartnerSignal.WIN_FIRST)
    state_win = replace(
        state,
        round_state=locked_round,
        players=tuple(
            replace(player, hand=mixed_hand, bot_state=partner_win)
            if player.player_id == 'partner'
            else player
            for player in state.players
        ),
    )
    decision_win = policy.decide(state_win, partner_win)
    assert decision_win.action is BotActionType.PLAY_CARD
    assert decision_win.card_index == 2

    # Sinal HOLD_WEAK: parceiro deve segurar a manilha e descartar carta fraca
    partner_hold = replace(partner.bot_state, pending_signal=PartnerSignal.HOLD_WEAK)
    state_hold = replace(
        state,
        round_state=locked_round,
        players=tuple(
            replace(player, hand=mixed_hand, bot_state=partner_hold)
            if player.player_id == 'partner'
            else player
            for player in state.players
        ),
    )
    decision_hold = policy.decide(state_hold, partner_hold)
    assert decision_hold.action is BotActionType.PLAY_CARD
    assert decision_hold.card_index in (0, 1)


def test_bot_truco_responses_fold_and_raise() -> None:
    """Valida fuga com mão fraca e aumento para 6 quando o Boss tem duas manilhas."""
    players = _make_bot_only_players(
        rival_1_role=BotRole.BOSS,
        rival_1_archetype=BotArchetype.CALCULATING,
    )
    policy = TrucoBotPolicy(rng=random.Random(5))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)
    engine.request_truco('hero_bot')

    state = engine.get_state()
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR
    weak_hand, _ = _build_hands_for_manilha(manilha_rank)
    rival_1 = state.get_player('rival_1')
    assert rival_1.bot_state is not None

    # Cenário 1: calculista sem blefe e com cartas baixas corre do truco
    weak_bot = replace(rival_1.bot_state, bluff_tendency=0.0)
    state_weak = replace(
        state,
        players=tuple(
            replace(player, hand=weak_hand, bot_state=weak_bot)
            if player.player_id == 'rival_1'
            else player
            for player in state.players
        ),
    )
    assert policy.decide(state_weak, weak_bot).action is BotActionType.FOLD_TRUCO

    # Cenário 2: Boss com Zap e Copas sobe a aposta para 6
    boss_bot = replace(rival_1.bot_state, archetype=BotArchetype.BOSS)
    double_manilha = (
        Card(rank=manilha_rank, suit=CardSuit.CLUBS),
        Card(rank=manilha_rank, suit=CardSuit.HEARTS),
        weak_hand[0],
    )
    state_strong = replace(
        state,
        players=tuple(
            replace(player, hand=double_manilha, bot_state=boss_bot)
            if player.player_id == 'rival_1'
            else player
            for player in state.players
        ),
    )
    assert policy.decide(state_strong, boss_bot).action is BotActionType.RAISE_TRUCO


def test_bot_economizes_strong_card_when_partner_leads_trick() -> None:
    """Verifica se o bot descarta carta fraca quando o parceiro já vence a vaza."""
    players = _make_bot_only_players()
    policy = TrucoBotPolicy(rng=random.Random(15))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    state = engine.get_state()
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR
    hero_hand = state.get_player('hero_bot').hand
    rival_hand = state.get_player('rival_1').hand

    hero_best_idx = max(
        range(len(hero_hand)),
        key=lambda idx: get_card_strength(hero_hand[idx], manilha_rank),
    )
    rival_worst_idx = min(
        range(len(rival_hand)),
        key=lambda idx: get_card_strength(rival_hand[idx], manilha_rank),
    )
    engine.play_card('hero_bot', hero_best_idx)
    engine.play_card('rival_1', rival_worst_idx)

    after_two_plays = engine.get_state()
    assert after_two_plays.current_turn_player_id == 'partner'

    weak_hand, _ = _build_hands_for_manilha(manilha_rank)
    copas_and_weak = (
        Card(rank=manilha_rank, suit=CardSuit.HEARTS),
        weak_hand[0],
        weak_hand[1],
    )
    partner = after_two_plays.get_player('partner')
    assert partner.bot_state is not None
    calm_partner = replace(partner.bot_state, bluff_tendency=0.0)

    active_bet = replace(
        after_two_plays.round_state.bet,
        current_value=3,
        requester_team=TeamId.TEAM_A,
    )
    patched_state = replace(
        after_two_plays,
        round_state=replace(after_two_plays.round_state, bet=active_bet),
        players=tuple(
            replace(player, hand=copas_and_weak, bot_state=calm_partner)
            if player.player_id == 'partner'
            else player
            for player in after_two_plays.players
        ),
    )

    decision = policy.decide(patched_state, calm_partner)
    assert decision.action is BotActionType.PLAY_CARD
    assert decision.card_index in (1, 2)


def test_iron_hand_prevents_bots_from_requesting_truco() -> None:
    """Garante que na Mão de Ferro (11x11) os bots jogam cartas sem pedir truco."""
    players = _make_bot_only_players(
        rival_1_role=BotRole.BOSS,
        rival_1_archetype=BotArchetype.AGGRESSIVE,
    )
    policy = TrucoBotPolicy(rng=random.Random(8))
    engine = PaulistaTrucoEngine(
        players=players,
        initial_scores=TeamScores(team_a=11, team_b=11),
        auto_start=True,
        bot_policy=policy,
    )

    state = engine.get_state()
    assert state.round_state.is_iron_hand is True
    assert state.phase is MatchPhase.PLAYING

    # Mesmo com arquétipo agressivo e tendência máxima de blefe, não pede truco
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR
    _, manilha_hand = _build_hands_for_manilha(manilha_rank)
    rival_1 = state.get_player('rival_1')
    assert rival_1.bot_state is not None
    aggressive_bot = replace(rival_1.bot_state, bluff_tendency=1.0)
    iron_state = replace(
        state,
        current_turn_player_id='rival_1',
        players=tuple(
            replace(player, hand=manilha_hand, bot_state=aggressive_bot)
            if player.player_id == 'rival_1'
            else player
            for player in state.players
        ),
    )

    decision = policy.decide(iron_state, aggressive_bot)
    assert decision.action is BotActionType.PLAY_CARD


def test_bot_bluff_activation_sets_is_bluff_flag() -> None:
    """Verifica se um bot agressivo com mão fraca ativa a sinalização de blefe."""
    players = _make_bot_only_players(
        rival_1_archetype=BotArchetype.AGGRESSIVE,
    )
    policy = TrucoBotPolicy(rng=random.Random(21))
    engine = PaulistaTrucoEngine(players=players, auto_start=True, bot_policy=policy)

    state = engine.get_state()
    manilha_rank = state.round_state.manilha_rank or CardRank.FOUR
    weak_hand, _ = _build_hands_for_manilha(manilha_rank)
    rival_1 = state.get_player('rival_1')
    assert rival_1.bot_state is not None
    bluffer_bot = replace(rival_1.bot_state, bluff_tendency=1.0)

    bluff_state = replace(
        state,
        current_turn_player_id='rival_1',
        players=tuple(
            replace(player, hand=weak_hand, bot_state=bluffer_bot)
            if player.player_id == 'rival_1'
            else player
            for player in state.players
        ),
    )

    decision = policy.decide(bluff_state, bluffer_bot)
    assert decision.action is BotActionType.REQUEST_TRUCO
    assert decision.is_bluff is True
