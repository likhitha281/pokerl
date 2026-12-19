"""Phase 5: GRPO with a verifiable, simulator-derived reward (RLVR).

Reward for a completion = estimated win-probability Q(s, a) of the move it names (computed from simulator
rollouts), -1 for illegal/unparseable output. GRPO normalises rewards within each group of sampled
completions, so what is learned is "pick moves better than the model's own alternatives".

This is single-step (state-level) RL. Full multi-turn episodic GRPO (reward = battle outcome only, the
"sparse reward" experiment) needs environment rollouts inside the training loop; see README roadmap.

Defaults follow recent GRPO fixes: no length/std bias (loss_type="dr_grpo"), no KL term (beta=0), as in
Dr. GRPO / DAPO. Check your installed TRL version supports these options.
"""
import argparse
import json

from datasets import Dataset
from peft import LoraConfig
from trl import GRPOConfig, GRPOTrainer

from .datasets import load, to_grpo

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/steps.jsonl")
ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--out", default="checkpoints/grpo")
ap.add_argument("--generations", type=int, default=8)
ap.add_argument("--use-vllm", action="store_true")
a = ap.parse_args()


def _text(c):
    return c[0]["content"] if isinstance(c, list) else c


def parse_move(text, moves):
    s, e = text.find("{"), text.rfind("}")
    try:
        obj = json.loads(text[s:e + 1])
        return moves.index(obj["move"]) if obj.get("action") == "MOVE" else None
    except Exception:
        return None


def battle_reward(prompts, completions, q, moves, **kw):
    out = []
    for c, qs, ms in zip(completions, q, moves):
        i = parse_move(_text(c), ms)
        out.append(-1.0 if i is None or qs[i] is None else float(qs[i]))  # illegal/exhausted move = -1
    return out


ds = Dataset.from_list(to_grpo(load(a.data)))
cfg = GRPOConfig(output_dir=a.out, num_generations=a.generations, max_completion_length=48,
                 per_device_train_batch_size=a.generations * 2, gradient_accumulation_steps=4,
                 learning_rate=1e-5, beta=0.0, loss_type="dr_grpo", scale_rewards=False, temperature=1.0,
                 use_vllm=a.use_vllm, vllm_mode="colocate" if a.use_vllm else None, bf16=True,
                 logging_steps=5, report_to="none")
GRPOTrainer(model=a.model, reward_funcs=battle_reward, args=cfg, train_dataset=ds,
            peft_config=LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM")).train()
