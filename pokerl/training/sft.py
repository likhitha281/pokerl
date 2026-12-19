"""Phase 4: supervised fine-tuning (LoRA) on best-Q moves.   python -m pokerl.training.sft --data data/steps.jsonl"""
import argparse

from datasets import Dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

from .datasets import load, to_sft

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/steps.jsonl")
ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--out", default="checkpoints/sft")
ap.add_argument("--epochs", type=int, default=2)
a = ap.parse_args()

ds = Dataset.from_list(to_sft(load(a.data)))
cfg = SFTConfig(output_dir=a.out, num_train_epochs=a.epochs, per_device_train_batch_size=8,
                gradient_accumulation_steps=4, learning_rate=1e-4, logging_steps=10, bf16=True,
                completion_only_loss=True, report_to="none", save_strategy="epoch")
SFTTrainer(model=a.model, args=cfg, train_dataset=ds,
           peft_config=LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM")).train()
