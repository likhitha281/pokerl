"""Evaluate an agent in-distribution vs out-of-distribution.

    python -m pokerl.evaluation.generalization --pairs 100
"""
from __future__ import annotations

import argparse

from ..agents.heuristic_agent import HeuristicAgent
from ..agents.random_agent import RandomAgent
from ..environment.types import ALL_TYPES, HELDOUT_TYPES, TRAIN_TYPES, Type, build_chart
from .match import paired_games

SHIFTED_CHART = build_chart({(Type.WATER, Type.FIRE): 1.0, (Type.FIRE, Type.GRASS): 1.0})  # silent rule change

SPLITS = {
    "in-dist (train types)": dict(types_a=TRAIN_TYPES),
    "unseen types": dict(types_a=HELDOUT_TYPES, types_b=HELDOUT_TYPES),
    "train vs unseen": dict(types_a=TRAIN_TYPES, types_b=HELDOUT_TYPES),
    "weather shift (sun)": dict(types_a=TRAIN_TYPES, weather="sun"),
    "modified type chart": dict(types_a=TRAIN_TYPES, chart=SHIFTED_CHART),
}


def evaluate(agent, reference=None, pairs: int = 100, seed: int = 1) -> dict[str, float]:
    """Score of `agent` vs `reference` (default: random) per split; 0.5 = parity."""
    reference = reference or RandomAgent(1)
    out = {}
    for name, kw in SPLITS.items():
        sa, _, g = paired_games(agent, reference, pairs, seed, **kw)
        out[name] = sa / g
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=int, default=100)
    a = ap.parse_args()
    for k, v in evaluate(HeuristicAgent(), pairs=a.pairs).items():
        print(f"type-aware vs random | {k:<24} win rate {v:.3f}")
