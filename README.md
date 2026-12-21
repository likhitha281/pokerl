# PokéRL

Training language-model agents for strategic turn-based battles with SFT, DPO and GRPO — on a
Pokémon-inspired simulator we fully control (deterministic, seedable, modifiable for generalization tests).

**The LLM never controls the simulator.** It reads a text state and emits `{"action":"MOVE","move":"..."}`;
the environment validates and executes it.

## Status (read this first)

| Phase | Component | State |
|---|---|---|
| 1 | Simulator (v0.2 dynamics), Gymnasium env, reward variants, Random / Greedy / Type-aware / MCTS agents, Elo tournament, gate script | **Implemented, tested (`pytest`, 12 tests)** |
| 1 | Generalization splits, reward-hacking demo | **Implemented, runs** |
| 2–3 | `LLMAgent` (OpenAI-compatible / vLLM, guided JSON), batched LLM eval | Written, **not yet run against a live server** |
| 4–6 | SFT / DPO / GRPO scripts (TRL + LoRA), step-level data generation | Data generation **runs**; trainers **not yet run on a GPU** — expect small API fixes depending on TRL version |
| 8 | Playable UI: local server, terminal, and static GitHub Pages build (Pyodide) | **Implemented**. Python-in-Pyodide tested in Node; the page itself is **not yet checked in a real browser** |
| 7–8 | Human preference labelling UI, multi-turn episodic GRPO, 3v3 switching | Not started |

### Phase-1 gate: strategic headroom (v0.2 dynamics)
v0.1 failed this gate: games lasted ~2 turns and no utility move ever paid for its tempo, so greedy was
near-optimal. v0.2 changes: damage constant 0.5→0.13 (games ~6–9 turns), poison 1/8→1/16 per turn,
Recover (3 uses) and Protect (4 uses) are limited resources, MCTS/agents respect move legality.

Measured with side-swapped paired games (`python -m pokerl.evaluation.gate`, results in `results/`):

| Comparison | Score (95% CI) | Verdict |
|---|---|---|
| type-aware vs its **damage-only** ablation | 0.73 (0.68–0.78) | utility moves now matter |
| type-aware vs greedy | 0.66 (0.60–0.71) | met |
| type-aware vs random | ~0.81 | met |
| MCTS vs greedy | 0.55 (0.46–0.64); 0.58 in tournament | weakly met |
| MCTS vs type-aware | 0.46 (0.37–0.55) | **not met** — indistinguishable from parity |
| greedy vs random | 0.56 (0.51–0.62) gate; 0.45 in tournament | **not met** — parity |

So the ladder that holds is `{type-aware, MCTS} > {greedy, random}`. Two rungs the original plan wanted do not hold:
- **greedy ≈ random.** Greedy no longer represents a good baseline because strong play now requires utility moves.
- **MCTS ≈ type-aware.** I tried decoupled UCT (random / greedy / heuristic playouts, up to 500 iterations),
  a matrix-game root solver, and a Monte-Carlo rollout planner; none reliably beat the heuristic (differences within noise).
  Search quality is limited by playout quality, and the hand-written heuristic already encodes the useful tactics.
  Treat **type-aware as the strongest reference agent**, not MCTS. Anything an LLM reaches above it would be a genuine win.

Reward-hacking demo (`results/reward_hacking.txt`): against a boss that can heal indefinitely and a healing
threshold of 40%, the farming policy never wins (0% over 100 turns) yet earns a flawed-reward return of 1.85 versus 0.60
for the policy that wins. Under the sparse reward it correctly scores 0.00 vs 1.00.

## Interactive 3D game (browser)
The browser game renders the battle with **Three.js / WebGL** and **glTF** models, while the **real Python simulator
runs in the browser via Pyodide** (or on a local server). The simulator stays authoritative for HP, damage, legality,
PP, status and opponent actions; the frontend only presents results.

Frontend modules in `pokerl/play/`:

| File | Role |
|---|---|
| `index.html` | Page, styling, AI-analysis section |
| `game-ui.js` | HUD, move panel, backend selection (server or Pyodide), game records and download |
| `battle3d.js` | Three.js scene, arena, lighting, camera moves, player and opponent creatures |
| `creature3d.js` | `Creature3D`: glTF loading, `AnimationMixer`, idle/attack/hit/faint with procedural fallbacks |
| `model-registry.js` | Creature name to model/scale/rotation, with a shared fallback model |
| `battle-director.js` | Turns the already-resolved Python turn into a sequenced presentation |
| `battle-effects.js` | Projectile and impact effects |
| `assets/` | glTF models, textures, audio (currently one model: `cinderox.gltf`) |

Both fighters are `Creature3D` instances loaded through the registry. Only one unique model exists today, so other
creatures reuse it while keeping their real names and types in the HUD. Add a dedicated model by adding one registry entry.

Build and serve the static site (the build copies `pokerl/play/*.js` and `assets/` automatically):
```bash
python scripts/build_site.py
python -m http.server -d site 8000      # http://localhost:8000
```

**Status of the game UI:** implemented: 3D arena, glTF player and opponent through the registry, directed turn
presentation, AI-analysis section. Not verified in a real browser by the author of this change (static checks, tests
and build only). Planned: dedicated camera-director module, per-type VFX for all ten types, intro and battle summary
screens, unique models per creature, audio.

## Play it yourself
```bash
python -m pokerl.play                          # browser UI at http://127.0.0.1:8765
python -m pokerl.play --cli --opponent mcts    # terminal mode (works over plain SSH)
python -m pokerl.play --llm-model grpo         # adds your vLLM-served model as an opponent
```
Opponents: random, greedy, type-aware, mcts (and `llm`). On a cluster, run it there and forward the port
(`ssh -L 8765:localhost:8765 user@host`). Finished games are appended to `data/human_games.jsonl`
(spec + move history), which can later be turned into human preference pairs for DPO.

## Deploy the game to GitHub Pages
GitHub Pages is static hosting, so the page runs the real Python package in the browser with
[Pyodide](https://pyodide.org) (pinned to 0.27.7, loaded from the jsDelivr CDN). There is no server and no
separate JavaScript port, so the website always matches the research code.

1. Push the repo to GitHub (`main` branch).
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. The `pages` workflow builds `site/` (`index.html` + `pokerl.zip`) and deploys it to
   `https://<your-username>.github.io/<repo-name>/`. The first visit downloads ~10 MB (Pyodide); later visits are cached.

Preview locally: `python scripts/build_site.py && python -m http.server -d site 8000`, then open http://localhost:8000.
In the hosted version, finished games are kept in the browser (localStorage) and can be saved with
**Download my games** (JSONL with the same format as `data/human_games.jsonl`). The `llm` opponent is only
available with the local server (`python -m pokerl.play`), since a static page cannot reach your GPU.

## Quickstart
```bash
pip install -e ".[dev]"
pytest -q
python -m pokerl.evaluation.tournament --pairs 100      # Elo league
python -m pokerl.evaluation.generalization              # train vs unseen types / rule shifts
python -m pokerl.evaluation.reward_hacking              # misspecified reward demo
```

LLM pipeline (needs a GPU; `pip install -e ".[train,serve]"`):
```bash
python -m pokerl.training.generate_trajectories --battles 2000 --out data/steps.jsonl
python -m pokerl.training.sft  --data data/steps.jsonl
python -m pokerl.training.dpo  --data data/steps.jsonl
python -m pokerl.training.grpo --data data/steps.jsonl --use-vllm
python -m pokerl.inference.vllm_server --lora grpo=checkpoints/grpo
python -m pokerl.evaluation.llm_eval --model grpo --opponent type-aware
```

## Techniques and where they come from
- **GRPO** (group-relative advantages, no value network): DeepSeekMath (Shao et al., 2024); used for reasoning in DeepSeek-R1 (2025).
- **GRPO fixes**: Dr. GRPO (Liu et al., 2025) removes length/std normalization bias; DAPO (Yu et al., 2025). `grpo.py` uses `loss_type="dr_grpo"`, `beta=0`.
- **RLVR**: the reward is computed by the simulator (rollout win-probability), not a learned reward model.
- **DPO** (Rafailov et al., 2023) on step-level pairs (best vs worst move by rollout value).
- **LoRA** (Hu et al., 2021) for all training; **vLLM** for batched inference with LoRA adapters and structured JSON decoding.
- **Bradley–Terry/Elo** league evaluation; **simultaneous-move MCTS** (decoupled UCT) as the planning baseline.
- Related work on LLMs for Pokémon battles worth reading before extending: PokéLLMon (2024), PokéChamp (2025), Metamon (2025).

## Honest scope notes
- GRPO here is **single-step** (per-state) RL with a simulator-derived reward. The "sparse win/loss only" experiment
  needs multi-turn rollouts inside the training loop (roadmap).
- MCTS sees the opponent's true stats and moves; it is a teacher/upper-bound planner, not a partial-information agent.
- The reward-hacking demo compares *hand-written policies* under a flawed reward; it motivates but does not
  replace training an RL agent on it.

## Layout
`pokerl/environment` simulator, rewards, Gym env, text rendering · `pokerl/agents` baselines + LLM agent ·
`pokerl/training` data/SFT/DPO/GRPO · `pokerl/inference` vLLM launcher · `pokerl/evaluation` tournament, generalization, reward hacking
