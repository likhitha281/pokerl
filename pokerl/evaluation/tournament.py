"""Round-robin tournament with Bradley-Terry / Elo ratings.

    python -m pokerl.evaluation.tournament --pairs 100
"""
from __future__ import annotations

import argparse
import itertools
import json
import math

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.mcts_agent import MCTSAgent
from ..agents.random_agent import RandomAgent
from .match import paired_games


def fit_elo(names: list[str], wins: dict[tuple[int, int], float], games: dict[tuple[int, int], float],
            iters: int = 500, anchor: float = 1000.0) -> dict[str, float]:
    """Bradley-Terry MLE via the MM algorithm. A 1-game prior against every opponent keeps ratings finite."""
    n = len(names)
    W = [[wins.get((i, j), 0.0) + (0.5 if i != j else 0) for j in range(n)] for i in range(n)]
    G = [[games.get((i, j), 0.0) + (1.0 if i != j else 0) for j in range(n)] for i in range(n)]
    p = [1.0] * n
    for _ in range(iters):
        new = []
        for i in range(n):
            num = sum(W[i])
            den = sum(G[i][j] / (p[i] + p[j]) for j in range(n) if j != i)
            new.append(num / den)
        g = math.exp(sum(math.log(x) for x in new) / n)
        p = [x / g for x in new]
    return {names[i]: anchor + 400 * math.log10(p[i]) for i in range(n)}


def run(agents: dict, pairs: int = 100, seed: int = 0) -> dict:
    names = list(agents)
    wins, games = {}, {}
    for i, j in itertools.combinations(range(len(names)), 2):
        sa, sb, g = paired_games(agents[names[i]], agents[names[j]], pairs, seed + i * 97 + j)
        wins[(i, j)], wins[(j, i)] = sa, sb
        games[(i, j)] = games[(j, i)] = g
        print(f"{names[i]:>12} vs {names[j]:<12} {sa:6.1f} - {sb:<6.1f}", flush=True)
    elo = fit_elo(names, wins, games)
    return {"elo": elo, "matches": {f"{names[i]} vs {names[j]}": [wins[(i, j)], wins[(j, i)]]
                                     for (i, j) in wins if i < j}}


def default_agents(mcts_iters: int = 100) -> dict:
    return {"random": RandomAgent(0), "greedy": GreedyAgent(0), "type-aware": HeuristicAgent(),
            "mcts": MCTSAgent(iterations=mcts_iters, seed=0)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=int, default=100)
    ap.add_argument("--mcts-iters", type=int, default=100)
    ap.add_argument("--out", default="results/tournament.json")
    a = ap.parse_args()
    res = run(default_agents(a.mcts_iters), a.pairs)
    print("\nPOKÉRL LEAGUE")
    for k, v in sorted(res["elo"].items(), key=lambda kv: -kv[1]):
        print(f"{k:<14}{v:7.0f}")
    import os
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=2)
