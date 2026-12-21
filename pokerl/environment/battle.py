"""Deterministic (seeded) 1v1 battle simulator with simultaneous action selection."""
from __future__ import annotations

import copy
import random

from .creature import Creature
from .moves import BOOST, DAMAGE, HEAL, POISON, PROTECT, Move
from .types import DEFAULT_CHART, Type

# Tunable rules (swept by evaluation/gate.py). Damage must be small relative to HP, otherwise games end in
# ~2 turns and utility moves can never pay for their tempo.
DAMAGE_K = 0.13
HEAL_SCALE = 1.0
POISON_FRAC = 16  # poison deals max_hp // POISON_FRAC per turn

WEATHER_BOOST = {"sun": {Type.FIRE: 1.5, Type.WATER: 0.5}, "rain": {Type.WATER: 1.5, Type.FIRE: 0.5}}


def stage_mult(s: int) -> float:
    return (2 + s) / 2 if s >= 0 else 2 / (2 - s)


class Battle:
    def __init__(self, a: Creature, b: Creature, seed: int = 0, weather: str = "none",
                 chart: dict | None = None, max_turns: int = 100):
        self.c = [a, b]
        self.seed, self.weather, self.max_turns = seed, weather, max_turns
        self.chart = chart or DEFAULT_CHART
        self.rng = random.Random(seed)
        self.turn = 1
        self.revealed: list[set[int]] = [set(), set()]  # revealed[s] = moves of side s seen by the foe
        self.history: list[tuple[int, int]] = []
        self.log: list[str] = []
        self.dealt = [0, 0]  # gross damage dealt by each side in the last step

    # ---- spec / replay (for reproducible datasets) ----
    def spec(self) -> dict:
        return dict(creatures=[c.to_dict() for c in self.c], seed=self.seed, weather=self.weather,
                    max_turns=self.max_turns)

    @staticmethod
    def from_spec(spec: dict, history=()) -> "Battle":
        a, b = (Creature.from_dict(d) for d in spec["creatures"])
        bt = Battle(a, b, spec["seed"], spec["weather"], None, spec["max_turns"])
        for x, y in history:
            bt.step(x, y)
        return bt

    def clone(self, reseed: int | None = None) -> "Battle":
        """Copy for planning. Reseed so simulations can't peek at the real future RNG draws."""
        b = copy.deepcopy(self)
        if reseed is not None:
            b.rng.seed(reseed)
        return b

    # ---- queries ----
    @property
    def done(self) -> bool:
        return self.c[0].fainted or self.c[1].fainted or self.turn > self.max_turns

    def winner(self) -> int | None:
        f0, f1 = self.c[0].fainted, self.c[1].fainted
        if f0 == f1:
            return None
        return 1 if f0 else 0

    def legal_actions(self, side: int) -> list[int]:
        c = self.c[side]
        return [i for i in range(len(c.moves)) if c.pp[i] > 0]

    def calc_damage(self, user: Creature, tgt: Creature, mv: Move, roll: float = 1.0) -> int:
        atk = user.attack * stage_mult(user.atk_stage)
        base = (mv.power * atk / tgt.defense) * DAMAGE_K + 2
        eff = self.chart[(mv.type, tgt.type)]
        stab = 1.5 if mv.type == user.type else 1.0
        wx = WEATHER_BOOST.get(self.weather, {}).get(mv.type, 1.0)
        return int(base * eff * stab * wx * roll) if eff > 0 else 0

    def damage_range(self, side: int, move_idx: int) -> tuple[int, int]:
        u, t, mv = self.c[side], self.c[1 - side], self.c[side].moves[move_idx]
        if mv.kind != DAMAGE:
            return (0, 0)
        return (max(1, self.calc_damage(u, t, mv, .85)), max(1, self.calc_damage(u, t, mv, 1.0))) \
            if self.chart[(mv.type, t.type)] > 0 else (0, 0)

    # ---- dynamics ----
    def step(self, a0: int, a1: int) -> dict:
        assert not self.done, "battle already finished"
        acts = [a0, a1]
        for s in (0, 1):  # illegal (exhausted) move -> first legal damaging move
            if self.c[s].pp[acts[s]] <= 0:
                acts[s] = next(i for i in self.legal_actions(s) if self.c[s].moves[i].kind == DAMAGE)
        a0, a1 = acts
        hp_before = [c.hp for c in self.c]
        self.dealt = [0, 0]
        self.events = []  # narration of this step (used by the play UI)
        for c in self.c:
            c.protected_prev, c.protected = c.protected, False
        order = sorted((0, 1), key=lambda s: (-self.c[s].moves[acts[s]].priority,
                                              -self.c[s].speed, self.rng.random()))
        for s in order:
            user, tgt, mv = self.c[s], self.c[1 - s], self.c[s].moves[acts[s]]
            if user.fainted or tgt.fainted:
                continue
            self.revealed[s].add(acts[s])
            if user.pp[acts[s]] < 999:
                user.pp[acts[s]] -= 1
            self._execute(s, user, tgt, mv)
        for c in self.c:  # end-of-turn poison
            if c.poisoned and not c.fainted:
                c.hp = max(0, c.hp - max(1, c.max_hp // POISON_FRAC))
                self.events.append(f"{c.name} is hurt by poison.")
        self.history.append((a0, a1))
        self.turn += 1
        return {"hp_before": hp_before, "hp_after": [c.hp for c in self.c], "dealt": list(self.dealt)}

    def _execute(self, s: int, user: Creature, tgt: Creature, mv: Move):
        if mv.kind == PROTECT:
            user.protected = not user.protected_prev
            self.events.append(f"{user.name} braced with Protect." if user.protected else f"{user.name}’s Protect failed.")
            return
        if mv.kind == HEAL:
            user.hp = min(user.max_hp, user.hp + int(user.max_hp * mv.magnitude * HEAL_SCALE))
            self.events.append(f"{user.name} used {mv.name} and recovered HP.")
        elif mv.kind == BOOST:
            user.atk_stage = min(3, user.atk_stage + int(mv.magnitude))
            self.events.append(f"{user.name} used {mv.name}. Attack rose.")
        elif mv.kind in (DAMAGE, POISON):
            if tgt.protected:
                self.events.append(f"{user.name} used {mv.name}, but {tgt.name} protected itself.")
                return
            if self.rng.random() * 100 >= mv.accuracy:
                self.events.append(f"{user.name} used {mv.name}, but it missed.")
                return
            if mv.kind == DAMAGE:
                dmg = self.calc_damage(user, tgt, mv, self.rng.uniform(.85, 1.0))
                self.dealt[s] += min(dmg, tgt.hp)
                tgt.hp = max(0, tgt.hp - dmg)
                e = self.chart[(mv.type, tgt.type)]
                note = " It’s super effective!" if e > 1 else " It’s not very effective." if 0 < e < 1 else " It had no effect." if e == 0 else ""
                self.events.append(f"{user.name} used {mv.name}: {dmg} damage.{note}")
            else:
                tgt.poisoned = True
                self.events.append(f"{user.name} used {mv.name}. {tgt.name} was poisoned.")
