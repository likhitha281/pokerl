"""Phase-1 gate: is there strategic headroom?  Prints score + 95% CI for each rung of the ladder.

    python -m pokerl.evaluation.gate --pairs 100 --mcts-pairs 50

Rungs: greedy>random, type-aware>greedy, mcts>type-aware, plus an ablation that removes the heuristic's
utility moves (if the ablation does not lose, utility moves still don't matter).
"""
from __future__ import annotations

import argparse
import math

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.mcts_agent import MCTSAgent
from ..agents.random_agent import RandomAgent
from ..environment.moves import DAMAGE
from .match import paired_games


class DamageOnlyHeuristic(HeuristicAgent):
    """Type-aware scoring, but restricted to damaging moves (ablation)."""
    name = "type-aware (damage only)"

    def act(self, b, side):
        a = super().act(b, side)
        return a if b.c[side].moves[a].kind == DAMAGE else GreedyAgent(0).act(b, side)


def report(label, a, b, pairs, seed):
    s, _, g = paired_games(a, b, pairs, seed)
    p = s / g
    se = math.sqrt(p * (1 - p) / g)
    print(f"{label:<44} {p:.3f}  [{p - 1.96 * se:.3f}, {p + 1.96 * se:.3f}]  n={g}", flush=True)
    return p - 1.96 * se > 0.5


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=int, default=100)
    ap.add_argument("--mcts-pairs", type=int, default=50)
    ap.add_argument("--mcts-iters", type=int, default=150)
    a = ap.parse_args()
    ok = [report("greedy > random", GreedyAgent(0), RandomAgent(1), a.pairs, 1),
          report("type-aware > greedy", HeuristicAgent(), GreedyAgent(0), a.pairs, 2),
          report("type-aware > damage-only type-aware (ablation)", HeuristicAgent(), DamageOnlyHeuristic(), a.pairs, 3),
          report("mcts > greedy", MCTSAgent(a.mcts_iters, seed=1), GreedyAgent(0), a.mcts_pairs, 4),
          report("mcts > type-aware", MCTSAgent(a.mcts_iters, seed=1), HeuristicAgent(), a.mcts_pairs, 5)]
    print("\nrungs with lower 95% bound > 0.5:", sum(ok), "/", len(ok))
