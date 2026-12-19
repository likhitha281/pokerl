from __future__ import annotations

import random

from ..environment.battle import Battle
from ..environment.teams import sample_matchup
from ..environment.types import TRAIN_TYPES


def play(agent0, agent1, battle: Battle) -> int | None:
    while not battle.done:
        battle.step(agent0.act(battle, 0), agent1.act(battle, 1))
    return battle.winner()


def paired_games(agent_a, agent_b, n_pairs: int, seed: int = 0, types_a=TRAIN_TYPES, types_b=None,
                 weather: str = "none", chart=None) -> tuple[float, float, int]:
    """Each matchup is played twice with sides swapped, removing team-strength luck.
    Returns (score_a, score_b, games); a draw counts as half a point."""
    rng = random.Random(seed)
    sa = sb = 0.0
    for _ in range(n_pairs):
        ca, cb = sample_matchup(rng, types_a, types_b)
        bs = rng.randrange(2 ** 31)
        for swap in (False, True):
            import copy
            x, y = copy.deepcopy(ca), copy.deepcopy(cb)
            if not swap:
                w = play(agent_a, agent_b, Battle(x, y, bs, weather, chart))
                a_won = None if w is None else w == 0
            else:
                w = play(agent_b, agent_a, Battle(y, x, bs, weather, chart))
                a_won = None if w is None else w == 1
            if a_won is None:
                sa += .5; sb += .5
            elif a_won:
                sa += 1
            else:
                sb += 1
    return sa, sb, 2 * n_pairs
