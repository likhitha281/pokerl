"""Element types and the type-effectiveness chart.

TRAIN_TYPES are used for training; HELDOUT_TYPES only appear in generalization tests.
"""
from __future__ import annotations

from enum import Enum


class Type(str, Enum):
    NORMAL = "Normal"
    FIRE = "Fire"
    WATER = "Water"
    GRASS = "Grass"
    ELECTRIC = "Electric"
    ROCK = "Rock"
    ICE = "Ice"
    STEEL = "Steel"
    PSYCHIC = "Psychic"
    GHOST = "Ghost"


TRAIN_TYPES = [Type.FIRE, Type.WATER, Type.GRASS, Type.ELECTRIC, Type.ROCK]
HELDOUT_TYPES = [Type.ICE, Type.STEEL, Type.PSYCHIC, Type.GHOST]
ALL_TYPES = [Type.NORMAL] + TRAIN_TYPES + HELDOUT_TYPES

T = Type
_RAW = {
    T.NORMAL: {T.ROCK: 0.5, T.STEEL: 0.5, T.GHOST: 0.0},
    T.FIRE: {T.GRASS: 2, T.ICE: 2, T.STEEL: 2, T.WATER: .5, T.FIRE: .5, T.ROCK: .5},
    T.WATER: {T.FIRE: 2, T.ROCK: 2, T.WATER: .5, T.GRASS: .5},
    T.GRASS: {T.WATER: 2, T.ROCK: 2, T.FIRE: .5, T.GRASS: .5, T.STEEL: .5, T.ICE: .5},
    T.ELECTRIC: {T.WATER: 2, T.GRASS: .5, T.ELECTRIC: .5},
    T.ROCK: {T.FIRE: 2, T.ICE: 2, T.STEEL: .5},
    T.ICE: {T.GRASS: 2, T.ICE: .5, T.FIRE: .5, T.WATER: .5, T.STEEL: .5},
    T.STEEL: {T.ICE: 2, T.ROCK: 2, T.FIRE: .5, T.WATER: .5, T.ELECTRIC: .5, T.STEEL: .5},
    T.PSYCHIC: {T.GHOST: 2, T.STEEL: .5, T.PSYCHIC: .5},
    T.GHOST: {T.PSYCHIC: 2, T.GHOST: 2, T.NORMAL: 0.0},
}


def build_chart(overrides: dict | None = None) -> dict[tuple[Type, Type], float]:
    """Return {(attacker, defender): multiplier}. `overrides` lets tests modify rules."""
    chart = {(a, d): 1.0 for a in Type for d in Type}
    for a, row in _RAW.items():
        for d, m in row.items():
            chart[(a, d)] = float(m)
    if overrides:
        chart.update(overrides)
    return chart


DEFAULT_CHART = build_chart()
