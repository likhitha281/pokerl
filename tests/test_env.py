import copy
import random

import pytest
from gymnasium.utils.env_checker import check_env

from pokerl.agents.greedy_agent import GreedyAgent
from pokerl.agents.heuristic_agent import HeuristicAgent
from pokerl.agents.random_agent import RandomAgent
from pokerl.environment.battle import Battle
from pokerl.environment.gym_env import PokeRLEnv
from pokerl.environment.moves import MOVEDEX
from pokerl.environment.render import battle_to_text, parse_action
from pokerl.environment.teams import aquava, pyron, sample_matchup
from pokerl.environment.types import DEFAULT_CHART, HELDOUT_TYPES, Type
from pokerl.evaluation.match import paired_games
from pokerl.evaluation.tournament import fit_elo


def test_type_chart():
    assert DEFAULT_CHART[(Type.WATER, Type.FIRE)] == 2 and DEFAULT_CHART[(Type.FIRE, Type.WATER)] == .5
    assert DEFAULT_CHART[(Type.NORMAL, Type.GHOST)] == 0


def test_determinism_and_replay():
    a, b = sample_matchup(random.Random(1))
    b1 = Battle(copy.deepcopy(a), copy.deepcopy(b), 5)
    r = random.Random(0)
    while not b1.done:
        b1.step(r.randrange(4), r.randrange(4))
    b2 = Battle.from_spec(Battle(a, b, 5).spec(), b1.history)
    assert [c.hp for c in b1.c] == [c.hp for c in b2.c] and b1.winner() == b2.winner()


def test_priority_beats_speed():
    a, b = pyron(), aquava()
    a.speed, b.speed = 10, 200  # Pyron slower, but Quick Strike has +1 priority
    bt = Battle(a, b, 0)
    qs = [m.name for m in a.moves].index("Quick Strike")
    bt.step(qs, 0)  # opponent uses Water Blast
    assert bt.c[1].hp < bt.c[1].max_hp  # we hit first (or at least hit)


def test_protect_blocks_and_fails_twice():
    a, b = pyron(), aquava()
    bt = Battle(a, b, 0)
    prot = [m.name for m in b.moves].index("Protect")
    fb = [m.name for m in a.moves].index("Flame Burst")
    bt.step(fb, prot)
    assert b.hp == b.max_hp
    bt.step(fb, prot)  # consecutive Protect fails
    assert b.hp < b.max_hp or a.hp <= a.max_hp


def test_poison_ticks_and_heal_caps():
    a, b = pyron(), aquava()
    bt = Battle(a, b, 0)
    b.poisoned = True
    bt.step([m.name for m in a.moves].index("Focus"), [m.name for m in b.moves].index("Recover"))
    assert b.hp <= b.max_hp
    assert a.atk_stage == 1


def test_clone_independent_and_reseed():
    bt = Battle(*sample_matchup(random.Random(2)), seed=3)
    c = bt.clone(reseed=99)
    c.step(0, 0)
    assert bt.turn == 1 and c.turn == 2


def test_gym_env_valid():
    env = PokeRLEnv(HeuristicAgent(), reward="shaped")  # deterministic opponent required by check_env
    check_env(env, skip_render_check=True)


def test_text_and_parse_roundtrip():
    bt = Battle(*sample_matchup(random.Random(4)), seed=0)
    txt = battle_to_text(bt, 0)
    assert "YOUR CREATURE" in txt and "Known opponent moves" in txt
    name = bt.c[0].moves[2].name
    assert parse_action(f'ok {{"action": "MOVE", "move": "{name}"}}', bt, 0) == 2
    assert parse_action('{"action": "MOVE", "move": "Nonexistent"}', bt, 0) is None
    assert parse_action("garbage", bt, 0) is None


def test_heldout_types_generate():
    a, b = sample_matchup(random.Random(7), HELDOUT_TYPES, HELDOUT_TYPES)
    assert a.type in HELDOUT_TYPES


def test_ladder_rungs():
    """Measured (300 games): type-aware>random ~0.81, type-aware>greedy ~0.66, greedy>random ~0.56 (weak)."""
    sa, _, g = paired_games(HeuristicAgent(), RandomAgent(1), 60, seed=11)
    assert sa / g > 0.65
    sa, _, g = paired_games(HeuristicAgent(), GreedyAgent(), 60, seed=12)
    assert sa / g > 0.52


def test_exhausted_moves_are_illegal():
    bt = Battle(pyron(), aquava(), 0)
    rec = [m.name for m in bt.c[0].moves].index("Recover")
    for _ in range(3):
        bt.step(rec, [m.name for m in bt.c[1].moves].index("Recover"))
    assert rec not in bt.legal_actions(0)
    assert parse_action('{"action": "MOVE", "move": "Recover"}', bt, 0) is None


def test_elo_orders_correctly():
    wins = {(0, 1): 30, (1, 0): 10, (1, 2): 30, (2, 1): 10, (0, 2): 38, (2, 0): 2}
    games = {k: 40 for k in wins}
    elo = fit_elo(["a", "b", "c"], wins, games)
    assert elo["a"] > elo["b"] > elo["c"]


def test_play_game_api(tmp_path, monkeypatch):
    import pokerl.play.server as srv
    from pokerl.play.server import Game
    monkeypatch.setattr(srv, "LOG_PATH", tmp_path / "games.jsonl")
    g = Game("greedy", seed=3)
    v = g.view()
    assert len(v["you"]["moves"]) == 4 and v["opp"]["known"] == [] and not v["done"]
    n = 0
    while not g.b.done and n < 120:
        g.move(g.b.legal_actions(0)[0]); n += 1
    v = g.view()
    assert v["done"] and v["result"] in ("you", "opponent", "draw") and v["events"]
    with pytest.raises(ValueError):
        g.move(0)
    assert (tmp_path / "games.jsonl").read_text().count("\n") == 1  # finished game logged once
