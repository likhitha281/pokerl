"""Game logic shared by the local server and the in-browser (Pyodide) build. No file or network I/O."""
from __future__ import annotations

import json
import random
import time
import uuid

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.mcts_agent import MCTSAgent
from ..agents.random_agent import RandomAgent
from ..environment.battle import Battle
from ..environment.moves import DAMAGE
from ..environment.teams import sample_matchup

OPPONENTS = {"random": lambda: RandomAgent(), "greedy": lambda: GreedyAgent(),
             "type-aware": lambda: HeuristicAgent(), "mcts": lambda: MCTSAgent(iterations=60)}
ON_FINISH = None  # optional callback(record) fired once when a battle ends
GAMES: dict = {}


class Game:
    def __init__(self, opponent: str, seed: int | None = None):
        rng = random.Random(seed)
        a, b = sample_matchup(rng)
        self.b = Battle(a, b, rng.randrange(2 ** 31))
        self.opponent, self.agent = opponent, OPPONENTS[opponent]()
        self.id, self.events, self.logged = uuid.uuid4().hex[:8], [f"A wild {b.name} appears!"], False

    def record(self) -> dict:
        return dict(ts=time.time(), opponent=self.opponent, spec=self.b.spec(), history=self.b.history,
                    winner=self.b.winner())

    def move(self, idx: int):
        if self.b.done:
            raise ValueError("The battle is over. Start a new one.")
        if idx not in self.b.legal_actions(0):
            raise ValueError("That move has no uses left.")
        self.b.step(idx, self.agent.act(self.b, 1))
        self.events = list(self.b.events)
        if self.b.done and not self.logged:
            self.logged = True
            if ON_FINISH:
                ON_FINISH(self.record())

    def view(self) -> dict:
        b = self.b
        me, op = b.c
        w = b.winner() if b.done else None
        moves = [dict(name=m.name, type=m.type.value, kind=m.kind, text=m.describe(), power=m.power,
                      accuracy=m.accuracy, priority=m.priority, pp=me.pp[i] if me.pp[i] < 999 else None,
                      legal=me.pp[i] > 0, eff=b.chart[(m.type, op.type)] if m.kind == DAMAGE else None)
                 for i, m in enumerate(me.moves)]
        plate = lambda c: dict(name=c.name, type=c.type.value, hp=c.hp, max_hp=c.max_hp,
                               atk_stage=c.atk_stage, poisoned=c.poisoned, speed=c.speed)
        return dict(id=self.id, turn=b.turn, done=b.done, opponent=self.opponent, weather=b.weather,
                    result=None if not b.done else ("draw" if w is None else "you" if w == 0 else "opponent"),
                    you=dict(plate(me), moves=moves),
                    opp=dict(plate(op), known=[op.moves[i].name for i in sorted(b.revealed[1]) ],
                             unknown=len(op.moves) - len(b.revealed[1])),
                    events=self.events,
                    record=self.record() if b.done else None)


def handle(path: str, body: dict) -> tuple[int, object]:
    """Transport-independent API used by both the HTTP server and the browser build."""
    try:
        path = path.lstrip("/")
        if path == "api/opponents":
            return 200, list(OPPONENTS)
        if path == "api/new":
            opp = body.get("opponent", "type-aware")
            if opp not in OPPONENTS:
                raise ValueError(f"Unknown opponent: {opp}")
            g = Game(opp, body.get("seed"))
            GAMES[g.id] = g
            return 200, g.view()
        if path == "api/move":
            g = GAMES.get(body.get("id"))
            if g is None:
                raise ValueError("Game not found. Start a new battle.")
            g.move(int(body["move"]))
            return 200, g.view()
        return 404, {"error": "not found"}
    except (ValueError, KeyError, TypeError) as e:
        return 400, {"error": str(e)}


def handle_json(path: str, body_json: str = "{}") -> str:
    status, obj = handle(path, json.loads(body_json or "{}"))
    return json.dumps({"status": status, "body": obj})
