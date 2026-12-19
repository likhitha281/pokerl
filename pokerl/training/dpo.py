"""Phase 6: DPO on step-level preference pairs (best vs worst Q move). Optionally start from the SFT adapter.
Human trajectory-level preferences (see README) can be mixed in via --extra-pairs (jsonl with prompt/chosen/rejected)."""
import argparse
import json

from datasets import Dataset
from peft import LoraConfig
from trl import DPOConfig, DPOTrainer

from .datasets import load, to_dpo

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/steps.jsonl")
ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--extra-pairs", default=None)
ap.add_argument("--out", default="checkpoints/dpo")
ap.add_argument("--beta", type=float, default=0.1)
a = ap.parse_args()

pairs = to_dpo(load(a.data))
if a.extra_pairs:
    pairs += [json.loads(l) for l in open(a.extra_pairs)]
cfg = DPOConfig(output_dir=a.out, beta=a.beta, num_train_epochs=1, per_device_train_batch_size=4,
                gradient_accumulation_steps=8, learning_rate=5e-6, logging_steps=10, bf16=True,
                report_to="none")
DPOTrainer(model=a.model, args=cfg, train_dataset=Dataset.from_list(pairs),
           peft_config=LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM")).train()
