"""LLM policy agent. Talks to any OpenAI-compatible server (vLLM, with optional LoRA adapter).

The LLM never touches the simulator: it emits JSON, we parse it and validate it is a legal action.
Invalid outputs fall back to a random legal move and are counted (invalid-action rate is a metric).
"""
from __future__ import annotations

import random

import requests

from ..environment.render import SYSTEM_PROMPT, battle_to_text, parse_action
from .base import Agent


def build_messages(battle, side) -> list[dict]:
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": battle_to_text(battle, side)}]


class LLMAgent(Agent):
    def __init__(self, model: str, base_url: str = "http://localhost:8000/v1", temperature: float = 0.0,
                 max_tokens: int = 48, guided: bool = True, seed: int = 0, name: str | None = None):
        self.model, self.url, self.temp, self.max_tokens, self.guided = model, base_url, temperature, max_tokens, guided
        self.rng = random.Random(seed)
        self.name = name or model
        self.calls = self.invalid = self.tokens = 0

    def act(self, battle, side):
        msgs = build_messages(battle, side)
        body = {"model": self.model, "messages": msgs, "temperature": self.temp, "max_tokens": self.max_tokens}
        if self.guided:  # vLLM structured decoding (param name is `guided_json` in vLLM<0.12, `structured_outputs` later)
            names = [m.name for m in battle.c[side].moves]
            body["guided_json"] = {"type": "object", "required": ["action", "move"],
                                   "properties": {"action": {"enum": ["MOVE"]}, "move": {"enum": names}}}
        r = requests.post(f"{self.url}/chat/completions", json=body, timeout=120).json()
        text = r["choices"][0]["message"]["content"]
        self.calls += 1
        self.tokens += r.get("usage", {}).get("completion_tokens", 0)
        idx = parse_action(text, battle, side)
        if idx is None:
            self.invalid += 1
            return self.rng.choice(battle.legal_actions(side))
        return idx

    @property
    def invalid_rate(self) -> float:
        return self.invalid / max(1, self.calls)
