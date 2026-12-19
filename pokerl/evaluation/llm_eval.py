"""Evaluate an LLM agent against baselines with many battles in flight, so vLLM can batch requests.

    python -m pokerl.evaluation.llm_eval --model grpo --opponent type-aware --pairs 50
"""
from __future__ import annotations

import argparse
import copy
import random
from concurrent.futures import ThreadPoolExecutor

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.llm_agent import LLMAgent
from ..agents.random_agent import RandomAgent
from ..environment.battle import Battle
from ..environment.teams import sample_matchup
from ..environment.types import HELDOUT_TYPES, TRAIN_TYPES
from .match import play

OPP = {"random": RandomAgent, "greedy": GreedyAgent, "type-aware": HeuristicAgent}


def one_game(agent, opp, ca, cb, seed, swap):
    x, y = copy.deepcopy(ca), copy.deepcopy(cb)
    if not swap:
        w = play(agent, opp, Battle(x, y, seed)); return 0.5 if w is None else float(w == 0)
    w = play(opp, agent, Battle(y, x, seed)); return 0.5 if w is None else float(w == 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--url", default="http://localhost:8000/v1")
    ap.add_argument("--opponent", default="type-aware", choices=OPP)
    ap.add_argument("--pairs", type=int, default=50)
    ap.add_argument("--heldout", action="store_true", help="use unseen creature types")
    ap.add_argument("--workers", type=int, default=64)
    a = ap.parse_args()
    agent = LLMAgent(a.model, a.url)
    types = HELDOUT_TYPES if a.heldout else TRAIN_TYPES
    rng = random.Random(123)
    jobs = []
    for _ in range(a.pairs):
        ca, cb = sample_matchup(rng, types)
        s = rng.randrange(2 ** 31)
        jobs += [(ca, cb, s, False), (ca, cb, s, True)]
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(lambda j: one_game(agent, OPP[a.opponent](), *j), jobs))
    print(f"{a.model} vs {a.opponent}: win rate {sum(res) / len(res):.3f} over {len(res)} games | "
          f"invalid-action rate {agent.invalid_rate:.3%} | tokens/action {agent.tokens / max(1, agent.calls):.1f}")


if __name__ == "__main__":
    main()
