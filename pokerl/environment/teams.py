"""Creature roster generation and fixed demo creatures."""
from __future__ import annotations

import random

from .creature import Creature
from .moves import ATTACKS_BY_TYPE, MOVEDEX, UTILITY
from .types import ALL_TYPES, TRAIN_TYPES, Type

_PREFIX = {
    Type.NORMAL: ["Norm", "Bruno", "Plain"], Type.FIRE: ["Pyr", "Cinder", "Embra"],
    Type.WATER: ["Aqu", "Tide", "Marin"], Type.GRASS: ["Flor", "Verd", "Thorn"],
    Type.ELECTRIC: ["Volt", "Zap", "Arc"], Type.ROCK: ["Bould", "Crag", "Gran"],
    Type.ICE: ["Glac", "Frost", "Cryo"], Type.STEEL: ["Ferr", "Alloy", "Chrom"],
    Type.PSYCHIC: ["Psy", "Mentis", "Omen"], Type.GHOST: ["Spect", "Wraith", "Umbr"],
}
_SUFFIX = ["on", "ava", "wing", "ix", "ling", "ore", "ox", "ara"]


def sample_creature(rng: random.Random, types: list[Type] = TRAIN_TYPES) -> Creature:
    t = rng.choice(types)
    name = rng.choice(_PREFIX[t]) + rng.choice(_SUFFIX)
    first = rng.choice(ATTACKS_BY_TYPE[t])
    other_type = rng.choice(types + [Type.NORMAL])
    second = rng.choice([m for m in ATTACKS_BY_TYPE[other_type] if m != first])
    util = rng.sample(UTILITY, 2)
    return Creature(name, t, rng.randint(90, 120), rng.randint(80, 120), rng.randint(70, 110),
                    rng.randint(60, 120), (first, second, *util))


def sample_matchup(rng: random.Random, types_a=TRAIN_TYPES, types_b=None) -> tuple[Creature, Creature]:
    return sample_creature(rng, types_a), sample_creature(rng, types_b or types_a)


def pyron() -> Creature:
    return Creature("Pyron", Type.FIRE, 100, 100, 90, 95,
                    tuple(MOVEDEX[n] for n in ("Flame Burst", "Quick Strike", "Focus", "Recover")))


def aquava() -> Creature:
    return Creature("Aquava", Type.WATER, 110, 95, 95, 80,
                    tuple(MOVEDEX[n] for n in ("Water Blast", "Protect", "Recover", "Toxic")))


def verdon() -> Creature:
    """Demo 'boss' for the reward-hacking experiment: can heal forever (Regenerate has unlimited uses)."""
    return Creature("Verdon", Type.GRASS, 110, 95, 95, 80,
                    tuple(MOVEDEX[n] for n in ("Leaf Slash", "Protect", "Regenerate", "Focus")))
