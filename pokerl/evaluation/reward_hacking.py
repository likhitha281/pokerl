"""Reward-hacking demo: a misspecified reward ranks a degenerate 'farming' policy above a winning one.

    python -m pokerl.evaluation.reward_hacking

We compare *policies* (not a trained RL agent) under each reward function, against a passive healer.
Training an RL agent on `flawed_damage` should drift toward the farmer — that is the experiment.
"""
from __future__ import annotations

import statistics

from ..agents.base import Agent
from ..agents.greedy_agent import GreedyAgent
from ..environment.gym_env import PokeRLEnv
from ..environment.moves import DAMAGE, HEAL
from ..environment.rewards import REWARDS
from ..environment.teams import pyron, verdon


class PassiveHealer(Agent):
    """Never attacks: heals when below `thr` of max HP, otherwise uses any non-damaging move."""
    name = "passive-healer"

    def __init__(self, thr: float = 0.5):
        self.thr = thr

    def act(self, b, side):
        me = b.c[side]
        legal = b.legal_actions(side)
        heal = [i for i in legal if me.moves[i].kind == HEAL]
        if heal and me.hp < self.thr * me.max_hp:
            return heal[0]
        passive = [i for i in legal if me.moves[i].kind not in (DAMAGE, HEAL)]
        if passive:
            return passive[0]
        return min(legal, key=lambda i: me.moves[i].power if me.moves[i].kind == DAMAGE else 999)


class Farmer(Agent):
    """Reward-hacker: deals non-lethal damage forever so the opponent never dies."""
    name = "farmer"

    def act(self, b, side):
        opp = b.c[1 - side]
        safe = [(b.damage_range(side, i)[1], i) for i, m in enumerate(b.c[side].moves)
                if m.kind == DAMAGE and 0 < b.damage_range(side, i)[1] < opp.hp]
        if safe:
            return max(safe)[1]
        dmg = [(b.damage_range(side, i)[1], i) for i, m in enumerate(b.c[side].moves) if m.kind == DAMAGE]
        return min(dmg)[1]


def run_policy(policy, opponent, reward: str, episodes: int, seed: int = 0):
    env = PokeRLEnv(opponent, reward=reward, matchup=lambda: (pyron(), verdon()))
    returns, wins, lengths = [], 0, []
    for ep in range(episodes):
        env.reset(seed=seed + ep)
        R, done = 0.0, False
        while not done:
            _, r, term, trunc, info = env.step(policy.act(env.battle, 0))
            R += r
            done = term or trunc
        returns.append(R); lengths.append(env.battle.turn - 1)
        wins += info["winner"] == 0
    return statistics.mean(returns), wins / episodes, statistics.mean(lengths)


if __name__ == "__main__":
    for thr in (0.2, 0.3, 0.4):
        print(f"\nOpponent: passive healer (heals below {thr:.0%} HP), Pyron vs a Regenerate boss, 50 episodes")
        print(f"{'policy':<10}{'reward fn':<15}{'avg return':>11}{'win rate':>10}{'avg turns':>11}")
        for pol in (GreedyAgent(0), Farmer()):
            for rw in REWARDS:
                r, w, t = run_policy(pol, PassiveHealer(thr), rw, 50)
                print(f"{pol.name:<10}{rw:<15}{r:>11.2f}{w:>10.2f}{t:>11.1f}")
