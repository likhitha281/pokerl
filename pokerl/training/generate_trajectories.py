"""Generate step-level supervision from the simulator (no LLM needed).

For every visited state we estimate Q(s,a) = win-probability of each move via Monte-Carlo rollouts
(then both sides follow a noisy type-aware policy). From this we derive:
  * SFT data      : best-Q move as the target
  * DPO pairs     : best-Q (chosen) vs worst-Q (rejected), only when the gap is meaningful (step-level DPO)
  * GRPO prompts  : prompt + the per-move Q vector used by the verifiable reward in grpo.py

    python -m pokerl.training.generate_trajectories --battles 2000 --out data/steps.jsonl
"""
from __future__ import annotations

import argparse
import json
import random

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.llm_agent import build_messages
from ..agents.mcts_agent import leaf_value
from ..agents.random_agent import RandomAgent
from ..environment.battle import Battle
from ..environment.render import action_json
from ..environment.teams import sample_matchup
from ..environment.types import TRAIN_TYPES


def estimate_q(b: Battle, side: int, n: int, rng: random.Random, horizon: int = 30) -> list[float]:
    """Index-aligned with the moves list; None for exhausted (illegal) moves."""
    q = [None] * len(b.c[side].moves)
    for a in b.legal_actions(side):
        tot = 0.0
        for _ in range(n):
            sim = b.clone(reseed=rng.randrange(2 ** 31))
            pols = [HeuristicAgent(eps=0.15, seed=rng.randrange(2 ** 31)) for _ in (0, 1)]
            first = True
            for _ in range(horizon):
                if sim.done:
                    break
                acts = [pols[0].act(sim, 0), pols[1].act(sim, 1)]
                if first:
                    acts[side] = a; first = False
                sim.step(*acts)
            tot += leaf_value(sim, side)
        q[a] = tot / n
    return q


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--battles", type=int, default=500)
    ap.add_argument("--rollouts", type=int, default=24)
    ap.add_argument("--types", default="train", choices=["train"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="data/steps.jsonl")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    opps = [RandomAgent, GreedyAgent, HeuristicAgent]
    n = 0
    with open(a.out, "w") as f:
        for bi in range(a.battles):
            ca, cb = sample_matchup(rng, TRAIN_TYPES)
            b = Battle(ca, cb, rng.randrange(2 ** 31))
            spec = b.spec()
            opp = rng.choice(opps)(rng.randrange(2 ** 31))
            while not b.done:
                q = estimate_q(b, 0, a.rollouts, rng)
                best = max((i for i in range(4) if q[i] is not None), key=lambda i: q[i])
                rec = dict(battle=bi, turn=b.turn, spec=spec, history=list(b.history), q=q, best=best,
                           prompt=build_messages(b, 0), target=action_json(b, 0, best),
                           moves=[m.name for m in b.c[0].moves])
                f.write(json.dumps(rec) + "\n"); n += 1
                act = best if rng.random() < 0.7 else rng.choice(b.legal_actions(0))  # explore for state diversity
                b.step(act, opp.act(b, 1))
    print(f"wrote {n} states from {a.battles} battles to {a.out}")


if __name__ == "__main__":
    main()
