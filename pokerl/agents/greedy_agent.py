import random

from ..environment.moves import DAMAGE
from .base import Agent


class GreedyAgent(Agent):
    """Picks the move with highest immediate expected damage (accuracy-weighted). Ignores priority/status."""
    name = "greedy"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)

    def act(self, battle, side):
        best, best_v = [], -1.0
        for i, m in enumerate(battle.c[side].moves):
            if battle.c[side].pp[i] <= 0:
                continue
            lo, hi = battle.damage_range(side, i)
            v = (lo + hi) / 2 * m.accuracy / 100 if m.kind == DAMAGE else 0.0
            if v > best_v + 1e-9:
                best, best_v = [i], v
            elif abs(v - best_v) <= 1e-9:
                best.append(i)
        return self.rng.choice(best)
