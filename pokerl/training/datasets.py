"""Turn steps.jsonl into SFT / DPO / GRPO datasets (conversational format for TRL)."""
from __future__ import annotations

import json


def _legal(q):
    return [v for v in q if v is not None]


def _gap(q):
    v = _legal(q)
    return max(v) - min(v)


def load(path: str) -> list[dict]:
    return [json.loads(l) for l in open(path)]


def to_sft(rows, min_gap: float = 0.1):
    """Only states where the best move is distinguishable (ties would teach 'always pick move 1')."""
    return [{"prompt": r["prompt"], "completion": [{"role": "assistant", "content": r["target"]}]}
            for r in rows if _gap(r["q"]) >= min_gap]


def to_dpo(rows, min_gap: float = 0.15):
    out = []
    for r in rows:
        q = r["q"]
        idx = [i for i, v in enumerate(q) if v is not None]
        hi, lo = max(idx, key=q.__getitem__), min(idx, key=q.__getitem__)
        if q[hi] - q[lo] < min_gap:
            continue
        fmt = lambda i: [{"role": "assistant", "content": json.dumps({"action": "MOVE", "move": r["moves"][i]})}]
        out.append({"prompt": r["prompt"], "chosen": fmt(hi), "rejected": fmt(lo)})
    return out


def to_grpo(rows, min_gap: float = 0.1):
    """Keep only states where the choice matters (otherwise reward has no signal)."""
    return [{"prompt": r["prompt"], "q": r["q"], "moves": r["moves"]}
            for r in rows if _gap(r["q"]) >= min_gap]
