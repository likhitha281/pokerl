# PokéRL

Training language-model agents for strategic turn-based battles with SFT, DPO and GRPO — on a
Pokémon-inspired simulator we fully control (deterministic, seedable, modifiable for generalization tests).

**The LLM never controls the simulator.** It reads a text state and emits `{"action":"MOVE","move":"..."}`;
the environment validates and executes it.

## Status (read this first)

| Phase | Component | State |
|---|---|---|
| 1 | Simulator, Gymnasium env, reward variants, Random / Greedy / Type-aware / MCTS agents, Elo tournament | **Implemented, tested (`pytest`)** |
| 1 | Generalization splits, reward-hacking demo | **Implemented, runs** |
| 2–3 | `LLMAgent` (OpenAI-compatible / vLLM, guided JSON), batched LLM eval | Written, **not yet run against a live server** |
| 4–6 | SFT / DPO / GRPO scripts (TRL + LoRA), step-level data generation | Data generation **runs**; trainers **not yet run on a GPU** — expect small API fixes depending on TRL version |
| 7–8 | Human-preference UI, multi-turn episodic GRPO, 3v3 switching | Not started |

### Known issue: the current ruleset has little strategic headroom
Measured on random movesets (paired games, side-swapped):

| Matchup | Score |
|---|---|
| type-aware vs random | ~0.73 |
| greedy vs random | ~0.70 |
| type-aware vs greedy | 0.49 (600 games) and 0.585 (200 games, other seed): at best a small edge |
| MCTS (300 iters) vs greedy | ~0.48 (80 games) |

Standard error is ~0.03–0.05 at these sample sizes, so treat gaps under ~0.1 as noise.

Ablating every utility move (heal / poison / Protect / Focus) from the heuristic changes nothing. So
picking the best damaging move is already near-optimal, and an LLM trained here could not show
"strategic reasoning beyond damage maximization". **Before training, tune the dynamics** so that stalling,
poison, Protect and priority can win games greedy loses (e.g. stronger/longer-lasting status, weaker raw damage,
low-accuracy-high-power traps, switching). The gate is: `mcts >> type-aware > greedy > random` in `tournament.py`.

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
- The reward-hacking demo compares *hand-written policies* under a flawed reward (margins are modest, see
  `reward_hacking.py` output); it motivates but does not replace training an RL agent on it.

## Layout
`pokerl/environment` simulator, rewards, Gym env, text rendering · `pokerl/agents` baselines + LLM agent ·
`pokerl/training` data/SFT/DPO/GRPO · `pokerl/inference` vLLM launcher · `pokerl/evaluation` tournament, generalization, reward hacking
