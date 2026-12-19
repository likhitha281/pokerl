"""Launch a vLLM OpenAI-compatible server, optionally with a LoRA adapter.

    python -m pokerl.inference.vllm_server --model Qwen/Qwen2.5-1.5B-Instruct --lora grpo=checkpoints/grpo
Then use LLMAgent(model="grpo") (the LoRA name) or LLMAgent(model="Qwen/Qwen2.5-1.5B-Instruct") for the base.
"""
import argparse
import os

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
ap.add_argument("--lora", action="append", default=[], help="name=path, repeatable")
ap.add_argument("--port", type=int, default=8000)
a = ap.parse_args()
cmd = ["vllm", "serve", a.model, "--port", str(a.port), "--max-model-len", "2048"]
if a.lora:
    cmd += ["--enable-lora", "--max-lora-rank", "64", "--lora-modules", *a.lora]
print(" ".join(cmd))
os.execvp(cmd[0], cmd)
