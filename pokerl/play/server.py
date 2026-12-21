"""Play against the agents. Browser UI (stdlib server, no extra deps) or terminal.

    python -m pokerl.play                      # http://127.0.0.1:8765
    python -m pokerl.play --cli --opponent type-aware
    python -m pokerl.play --llm-model grpo     # adds your vLLM-served model as an opponent

On a cluster: run it there and forward the port (ssh -L 8765:localhost:8765 ...).
Finished games are appended to data/human_games.jsonl (spec + move history), usable later for preference data.
"""
from __future__ import annotations

import argparse
import json
import random
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..agents.greedy_agent import GreedyAgent
from ..agents.heuristic_agent import HeuristicAgent
from ..agents.mcts_agent import MCTSAgent
from ..agents.random_agent import RandomAgent
from ..environment.battle import Battle
from ..environment.moves import DAMAGE
from ..environment.render import battle_to_text
from ..environment.teams import sample_matchup

STATIC = Path(__file__).with_name("index.html")
LOG_PATH = Path("data/human_games.jsonl")
OPPONENTS = {"random": lambda: RandomAgent(), "greedy": lambda: GreedyAgent(),
             "type-aware": lambda: HeuristicAgent(), "mcts": lambda: MCTSAgent(iterations=80)}


class Game:
    def __init__(self, opponent: str, seed: int | None = None):
        rng = random.Random(seed)
        a, b = sample_matchup(rng)
        self.b = Battle(a, b, rng.randrange(2 ** 31))
        self.opponent, self.agent = opponent, OPPONENTS[opponent]()
        self.id, self.events, self.logged = uuid.uuid4().hex[:8], [f"A wild {b.name} appears!"], False

    def move(self, idx: int):
        if self.b.done:
            raise ValueError("The battle is over. Start a new one.")
        if idx not in self.b.legal_actions(0):
            raise ValueError("That move has no uses left.")
        self.b.step(idx, self.agent.act(self.b, 1))
        self.events = list(self.b.events)
        if self.b.done and not self.logged:
            self.logged = True
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with LOG_PATH.open("a") as f:
                f.write(json.dumps(dict(ts=time.time(), opponent=self.opponent, spec=self.b.spec(),
                                        history=self.b.history, winner=self.b.winner())) + "\n")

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
                    events=self.events)


GAMES: dict[str, Game] = {}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._send(200, STATIC.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/opponents":
            return self._send(200, list(OPPONENTS))
        self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/new":
                opp = body.get("opponent", "type-aware")
                if opp not in OPPONENTS:
                    raise ValueError(f"Unknown opponent: {opp}")
                g = Game(opp, body.get("seed"))
                GAMES[g.id] = g
                return self._send(200, g.view())
            if self.path == "/api/move":
                g = GAMES.get(body.get("id"))
                if g is None:
                    raise ValueError("Game not found. Start a new battle.")
                g.move(int(body["move"]))
                return self._send(200, g.view())
            self._send(404, {"error": "not found"})
        except (ValueError, KeyError) as e:
            self._send(400, {"error": str(e)})


def play_cli(opponent: str):
    g = Game(opponent)
    while not g.b.done:
        print("\n" + battle_to_text(g.b, 0))
        legal = g.b.legal_actions(0)
        try:
            idx = int(input(f"Choose a move {[i + 1 for i in legal]}: ")) - 1
            g.move(idx)
        except (ValueError, EOFError) as e:
            print("Invalid choice:", e)
            continue
        print(*g.events, sep="\n")
    print("\nYou won!" if g.b.winner() == 0 else "\nYou lost." if g.b.winner() == 1 else "\nDraw.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--cli", action="store_true")
    ap.add_argument("--opponent", default="type-aware", choices=list(OPPONENTS))
    ap.add_argument("--llm-model", default=None, help="model name served by vLLM; adds an 'llm' opponent")
    ap.add_argument("--llm-url", default="http://localhost:8000/v1")
    a = ap.parse_args()
    if a.llm_model:
        from ..agents.llm_agent import LLMAgent
        OPPONENTS["llm"] = lambda: LLMAgent(a.llm_model, a.llm_url)
    if a.cli:
        return play_cli(a.opponent)
    print(f"PokéRL: open http://{a.host}:{a.port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()
