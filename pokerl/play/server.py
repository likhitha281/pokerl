"""Play against the agents locally. Browser UI (stdlib server, no extra deps) or terminal.

    python -m pokerl.play                      # http://127.0.0.1:8765
    python -m pokerl.play --cli --opponent type-aware
    python -m pokerl.play --llm-model grpo     # adds your vLLM-served model as an opponent

For the GitHub Pages build (no server) see scripts/build_site.py.
Finished games are appended to data/human_games.jsonl (spec + move history), usable later for preference data.
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..environment.render import battle_to_text
from . import game
from .game import OPPONENTS, Game, handle

STATIC = Path(__file__).with_name("index.html")
LOG_PATH = Path("data/human_games.jsonl")


def _log(record: dict):
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a") as f:
        f.write(json.dumps(record) + "\n")


game.ON_FINISH = _log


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
        self._send(*handle(self.path, {}))

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "invalid JSON"})
        self._send(*handle(self.path, body))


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
