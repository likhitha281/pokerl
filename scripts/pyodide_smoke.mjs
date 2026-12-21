// Smoke test: runs the built site/pokerl.zip inside Pyodide (Node). Usage: python scripts/build_site.py && npm i pyodide@0.27.7 && node scripts/pyodide_smoke.mjs
import { loadPyodide } from "pyodide";
import fs from "fs";
const t0 = Date.now();
const py = await loadPyodide();
py.unpackArchive(new Uint8Array(fs.readFileSync("site/pokerl.zip")), "zip");
py.runPython("from pokerl.play.game import handle_json");
const h = py.globals.get("handle_json");
const call = (p, b = {}) => JSON.parse(h(p, JSON.stringify(b)));
console.log("python", py.runPython("import sys; sys.version.split()[0]"), "boot ms", Date.now() - t0);
console.log("opponents", call("api/opponents").body);
for (const opp of ["random", "greedy", "type-aware", "mcts"]) {
  let g = call("api/new", { opponent: opp, seed: 7 }).body, n = 0, worst = 0;
  while (!g.done && n < 150) {
    const mv = g.you.moves.findIndex(m => m.legal);
    const t = Date.now();
    const r = call("api/move", { id: g.id, move: mv });
    worst = Math.max(worst, Date.now() - t);
    if (r.status !== 200) throw new Error(r.body.error);
    g = r.body; n++;
  }
  console.log(opp.padEnd(11), "turns", n, "result", g.result, "record?", !!g.record, "slowest move ms", worst);
}
console.log("bad id ->", call("api/move", { id: "x", move: 0 }));
