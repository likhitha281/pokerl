"""Gymnasium wrapper. Observation is numeric; use render.battle_to_text for the LLM view."""
from __future__ import annotations

import random

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from .battle import Battle
from .moves import BOOST, DAMAGE, HEAL, POISON, PROTECT
from .rewards import REWARDS, StepInfo
from .teams import sample_matchup
from .types import ALL_TYPES

_KINDS = [DAMAGE, HEAL, BOOST, POISON, PROTECT]
OBS_DIM = 6 + 2 * len(ALL_TYPES) + 3 + 4 * (5 + len(_KINDS))


def encode(b: Battle, side: int) -> np.ndarray:
    me, op = b.c[side], b.c[1 - side]
    v = [me.hp / me.max_hp, op.hp / op.max_hp, me.atk_stage / 3, op.atk_stage / 3,
         float(me.poisoned), float(op.poisoned)]
    for c in (me, op):
        v += [float(c.type == t) for t in ALL_TYPES]
    v += [float(b.weather == w) for w in ("none", "rain", "sun")]
    for i in range(4):
        m = me.moves[i]
        v += [m.power / 100, m.accuracy / 100, m.priority / 4, float(me.pp[i] > 0),
              b.chart[(m.type, op.type)] / 2 if m.kind == DAMAGE else 0.0]
        v += [float(m.kind == k) for k in _KINDS]
    return np.asarray(v, dtype=np.float32)


class PokeRLEnv(gym.Env):
    """Agent controls side 0. `opponent` is any object with .act(battle, side) -> int."""
    metadata = {"render_modes": ["ansi"]}

    def __init__(self, opponent, reward: str = "sparse", types=None, weather="none", max_turns=100,
                 matchup=None):
        self.opponent, self.reward_fn = opponent, REWARDS[reward]
        self.types, self.weather, self.max_turns, self.matchup = types, weather, max_turns, matchup
        self.action_space = spaces.Discrete(4)
        self.observation_space = spaces.Box(-1.0, 3.0, (OBS_DIM,), np.float32)
        self.battle: Battle | None = None

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        r = random.Random(int(self.np_random.integers(2 ** 31)))
        kw = {"types_a": self.types} if self.types else {}
        a, b = self.matchup() if self.matchup else sample_matchup(r, **kw)
        self.battle = Battle(a, b, r.randrange(2 ** 31), self.weather, max_turns=self.max_turns)
        return encode(self.battle, 0), {}

    def step(self, action):
        b = self.battle
        me, op = b.c
        pre = (me.hp / me.max_hp, op.hp / op.max_hp)
        b.step(int(action), int(self.opponent.act(b, 1)))
        w = b.winner() if b.done else None
        won = None if w is None else (w == 0)
        info = StepInfo(pre[0], me.hp / me.max_hp, pre[1], op.hp / op.max_hp, b.done, won, b.turn,
                    b.dealt[0] / op.max_hp)
        return encode(b, 0), self.reward_fn(info), b.done and (me.fainted or op.fainted), \
            b.turn > b.max_turns and not (me.fainted or op.fainted), {"winner": w}

    def render(self):
        from .render import battle_to_text
        return battle_to_text(self.battle, 0)
