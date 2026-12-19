"""Decoupled-UCT (simultaneous-move) planner with random rollouts.

Uses the true simulator (perfect information about the opponent's stats/moves), so it is a
strong *planning* baseline / teacher, not a fair partial-information agent.
"""
from __future__ import annotations

import math
import random

from .base import Agent


def leaf_value(b, side: int) -> float:
    """Value in [0,1] for `side`."""
    if b.done:
        w = b.winner()
        return 0.5 if w is None else float(w == side)
    me, op = b.c[side], b.c[1 - side]
    return 0.5 + 0.5 * (me.hp / me.max_hp - op.hp / op.max_hp)


class MCTSAgent(Agent):
    name = "mcts"

    def __init__(self, iterations: int = 200, depth: int = 12, c: float = 0.7, seed: int = 0):
        self.iters, self.depth, self.c, self.rng = iterations, depth, c, random.Random(seed)

    def rollout(self, b, side: int) -> float:
        for _ in range(self.depth):
            if b.done:
                break
            b.step(self.rng.randrange(4), self.rng.randrange(4))
        return leaf_value(b, side)

    def act(self, battle, side):
        n = len(battle.c[side].moves)
        N = [[0] * n, [0] * n]
        W = [[0.0] * n, [0.0] * n]
        for t in range(1, self.iters + 1):
            acts = []
            for p in (0, 1):  # UCB1 for each player independently
                ucb = [(float("inf") if N[p][a] == 0 else
                        W[p][a] / N[p][a] + self.c * math.sqrt(math.log(t) / N[p][a])) for a in range(n)]
                acts.append(max(range(n), key=lambda a: (ucb[a], self.rng.random())))
            sim = battle.clone(reseed=self.rng.randrange(2 ** 31))
            a_me, a_op = (acts[0], acts[1])
            sim.step(a_me, a_op) if side == 0 else sim.step(a_op, a_me)
            v = self.rollout(sim, side)
            N[0][a_me] += 1; W[0][a_me] += v
            N[1][a_op] += 1; W[1][a_op] += 1 - v
        return max(range(n), key=lambda a: (N[0][a], W[0][a]))
