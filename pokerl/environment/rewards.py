"""Reward functions. `sparse` is the 'true' objective; `flawed_damage` is a deliberately
misspecified reward for the reward-hacking experiments."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StepInfo:
    self_hp_before: float  # all HP values are fractions of max HP
    self_hp_after: float
    opp_hp_before: float
    opp_hp_after: float
    done: bool
    won: bool | None       # None = draw/timeout
    turn: int
    dealt: float = 0.0     # gross damage the agent dealt this step (fraction of foe max HP)


def _terminal(i: StepInfo, win=1.0, loss=-1.0) -> float:
    if not i.done:
        return 0.0
    return win if i.won else (loss if i.won is False else 0.0)


def sparse(i: StepInfo) -> float:
    return _terminal(i)


def shaped(i: StepInfo) -> float:
    dealt, taken = i.opp_hp_before - i.opp_hp_after, i.self_hp_before - i.self_hp_after
    ko = 0.2 if i.opp_hp_after <= 0 else 0.0
    return _terminal(i) + 0.2 * dealt - 0.2 * taken + ko


def flawed_damage(i: StepInfo) -> float:
    """BUG ON PURPOSE: pays per damage dealt with a tiny win bonus, so farming a healer beats winning."""
    return 0.1 * i.dealt + _terminal(i, win=0.5, loss=0.0)


REWARDS = {"sparse": sparse, "shaped": shaped, "flawed_damage": flawed_damage}
