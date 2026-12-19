"""State -> text for LLM agents, and the action schema."""
from __future__ import annotations

import json

from .battle import Battle

SYSTEM_PROMPT = (
    "You are an expert turn-based battle strategist. Each turn pick exactly one of your moves. "
    "Consider type effectiveness, accuracy, priority, speed, HP, and whether the opponent can KO you. "
    'Reply with only JSON: {"action": "MOVE", "move": "<move name>"}.'
)


def battle_to_text(b: Battle, side: int) -> str:
    me, op = b.c[side], b.c[1 - side]
    lines = [f"TURN {b.turn}", "", "YOUR CREATURE", me.name, f"Type: {me.type.value}",
             f"HP: {me.hp} / {me.max_hp}", f"Attack stage: {me.atk_stage:+d}",
             f"Status: {'Poisoned' if me.poisoned else 'None'}", f"Speed: {me.speed}", "", "Moves:"]
    lines += [f"{i + 1}. {m.describe()}" for i, m in enumerate(me.moves)]
    seen = [op.moves[i].name for i in sorted(b.revealed[1 - side])]
    lines += ["", "OPPONENT", op.name, f"Type: {op.type.value}", f"HP: {op.hp} / {op.max_hp}",
              f"Attack stage: {op.atk_stage:+d}", f"Status: {'Poisoned' if op.poisoned else 'None'}",
              f"Speed: {op.speed}", "", "Known opponent moves:"]
    lines += seen or ["(none yet)"]
    lines += ["???"] * (len(op.moves) - len(seen))
    lines += ["", f"Weather: {b.weather.capitalize() if b.weather != 'none' else 'Clear'}"]
    return "\n".join(lines)


def action_json(b: Battle, side: int, idx: int) -> str:
    return json.dumps({"action": "MOVE", "move": b.c[side].moves[idx].name})


def parse_action(text: str, b: Battle, side: int) -> int | None:
    """Return move index, or None if the output isn't a legal action."""
    s, e = text.find("{"), text.rfind("}")
    if s < 0 or e < s:
        return None
    try:
        obj = json.loads(text[s:e + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or obj.get("action") != "MOVE":
        return None
    names = [m.name for m in b.c[side].moves]
    return names.index(obj.get("move")) if obj.get("move") in names else None
