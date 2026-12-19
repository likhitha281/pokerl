"""Decoupled-UCT (simultaneous-move) planner at the root, with playouts.

Uses the true simulator (perfect information about the opponent's stats/moves), so it is a
strong *planning* baseline / teacher, not a fair partial-information agent.
"""
from __future__ import annotations

import math
import random

from .base import Agent
from .greedy_agent import GreedyAgent
from .heuristic_agent import HeuristicAgent


def leaf_value(b, side: int) -> float:
    """Value in [0,1] for `side`."""
    if b.done:
        w = b.winner()
        return 0.5 if w is None else float(w == side)
    me, op = b.c[side], b.c[1 - side]
    return 0.5 + 0.5 * (me.hp / me.max_hp - op.hp / op.max_hp)


class MCTSAgent(Agent):
    name = "mcts"

    def __init__(self, iterations: int = 200, depth: int = 20, c: float = 0.7, seed: int = 0,
                 rollout: str = "greedy", eps: float = 0.35):
        """rollout: 'random', 'greedy' (max-damage) or 'heuristic' (type-aware policy); all epsilon-noised."""
        self.iters, self.depth, self.c, self.rng = iterations, depth, c, random.Random(seed)
        self.rollout_kind, self.eps = rollout, eps
        self._g = HeuristicAgent() if rollout == "heuristic" else GreedyAgent(seed)

    def _pick(self, b, side: int) -> int:
        if self.rollout_kind == "random" or self.rng.random() < self.eps:
            return self.rng.choice(b.legal_actions(side))
        return self._g.act(b, side)

    def playout(self, b, side: int) -> float:
        for _ in range(self.depth):
            if b.done:
                break
            b.step(self._pick(b, 0), self._pick(b, 1))
        return leaf_value(b, side)

    def act(self, battle, side):
        legal = [battle.legal_actions(side), battle.legal_actions(1 - side)]
        n = len(battle.c[side].moves)
        N = [[0] * n, [0] * n]
        W = [[0.0] * n, [0.0] * n]
        for t in range(1, self.iters + 1):
            acts = []
            for p in (0, 1):  # UCB1 for each player independently, over legal moves only
                ucb = {a: (float("inf") if N[p][a] == 0 else
                           W[p][a] / N[p][a] + self.c * math.sqrt(math.log(t) / N[p][a])) for a in legal[p]}
                acts.append(max(ucb, key=lambda a: (ucb[a], self.rng.random())))
            sim = battle.clone(reseed=self.rng.randrange(2 ** 31))
            a_me, a_op = acts
            if side == 0:
                sim.step(a_me, a_op)
            else:
                sim.step(a_op, a_me)
            v = self.playout(sim, side)
            N[0][a_me] += 1; W[0][a_me] += v
            N[1][a_op] += 1; W[1][a_op] += 1 - v
        return max(legal[0], key=lambda a: (N[0][a], W[0][a]))


def solve_zero_sum(M: list[list[float]], iters: int = 400) -> list[float]:
    """Row player's maximin mixed strategy via fictitious play (M[i][j] = row player's value)."""
    r, c = len(M), len(M[0])
    row_cnt, col_cnt = [0] * r, [0] * c
    row_cnt[0] = col_cnt[0] = 1
    for _ in range(iters):
        br_r = max(range(r), key=lambda i: sum(M[i][j] * col_cnt[j] for j in range(c)))
        br_c = min(range(c), key=lambda j: sum(M[i][j] * row_cnt[i] for i in range(r)))
        row_cnt[br_r] += 1; col_cnt[br_c] += 1
    tot = sum(row_cnt)
    return [x / tot for x in row_cnt]


class MatrixPlanner(MCTSAgent):
    """Root planner for simultaneous moves: estimate the payoff matrix of (my move, foe move) pairs with
    playouts, solve the zero-sum matrix game, play the most likely action of the equilibrium strategy."""
    name = "planner"

    def __init__(self, samples: int = 10, depth: int = 20, seed: int = 0, rollout: str = "greedy",
                 eps: float = 0.35):
        super().__init__(iterations=0, depth=depth, seed=seed, rollout=rollout, eps=eps)
        self.samples = samples

    def act(self, battle, side):
        mine, theirs = battle.legal_actions(side), battle.legal_actions(1 - side)
        M = []
        for a in mine:
            row = []
            for b_ in theirs:
                tot = 0.0
                for _ in range(self.samples):
                    sim = battle.clone(reseed=self.rng.randrange(2 ** 31))
                    sim.step(a, b_) if side == 0 else sim.step(b_, a)
                    tot += self.playout(sim, side)
                row.append(tot / self.samples)
            M.append(row)
        p = solve_zero_sum(M)
        return mine[max(range(len(mine)), key=lambda i: p[i])]


class RolloutPlanner(MCTSAgent):
    """One-step lookahead + Monte-Carlo rollouts (policy improvement over a base policy).

    For each legal move: simulate it against an opponent drawn from `opp_model`, then let both sides follow
    the noisy base policy to the horizon. Picks the move with the best average value. This is the same estimator
    used to label training data (training/generate_trajectories.py)."""
    name = "rollout-planner"

    def __init__(self, samples: int = 24, depth: int = 25, eps: float = 0.15, seed: int = 0,
                 margin: float = 0.08):
        super().__init__(iterations=0, depth=depth, seed=seed, rollout="heuristic", eps=eps)
        self.samples, self.margin = samples, margin

    def act(self, battle, side):
        mine = battle.legal_actions(side)
        vals = []
        for a in mine:
            tot = 0.0
            for _ in range(self.samples):
                sim = battle.clone(reseed=self.rng.randrange(2 ** 31))
                b_ = self._pick(sim, 1 - side)
                sim.step(a, b_) if side == 0 else sim.step(b_, a)
                tot += self.playout(sim, side)
            vals.append(tot / self.samples)
        base = mine.index(self._g.act(battle, side))
        best = max(range(len(mine)), key=lambda i: vals[i])
        # Only deviate from the base policy when the improvement is larger than rollout noise.
        return mine[best] if vals[best] > vals[base] + self.margin else mine[base]
