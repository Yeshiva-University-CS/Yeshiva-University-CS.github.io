#!/usr/bin/env python3
import os
import sys
import json
import argparse
import functools
import gc
import re
import datetime

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_WORKSPACE = os.path.dirname(_SCRIPT_DIR)
_MAXTEXT_SRC = os.path.join(_WORKSPACE, "maxtext-main", "src")
if _MAXTEXT_SRC not in sys.path:
    sys.path.insert(0, _MAXTEXT_SRC)

os.environ.setdefault("MAXTEXT_REPO_ROOT", os.path.join(_WORKSPACE, "maxtext-main"))

import logging
import absl.logging
logging.getLogger().setLevel(logging.ERROR)
absl.logging.set_verbosity(absl.logging.ERROR)
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["JAX_CPP_MIN_LOG_LEVEL"] = "3"

try:
    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
except Exception:
    pass

import jax
import jax.numpy as jnp
from flax.linen import partitioning as nn_partitioning

from maxtext.configs import pyconfig
from maxtext.common import checkpointing
from maxtext.common.common_types import MODEL_MODE_TRAIN
from maxtext.layers import quantizations
from maxtext.models import models
from maxtext.utils import max_utils, maxtext_utils
from maxtext.utils.globals import MAXTEXT_CONFIGS_DIR
from transformers import AutoTokenizer

# ──────────────────────────────────────────────────────────────────────────────
# Base Model Presets
# ──────────────────────────────────────────────────────────────────────────────

BASE_PRESETS = {
    "gemma4-2b-base": {
        "model_name": "gemma4-2b",
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain",
        "run_name": "gemma4_2b_c4_hf_pretrain_2026-04-28-17-09",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "2B Base — 77K steps",
    },
    "gemma4-4b-base": {
        "model_name": "gemma4-4b",
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain",
        "run_name": "gemma4_4b_c4_hf_pretrain_2026-04-29-16-49",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "4B Base — 180K steps",
    },
}

PROMPTS = [
    "The capital of France is",
    "Once upon a time in a land far away",
    "The theory of relativity states that",
    "Artificial intelligence will",
    "The best way to learn a new language is",
    "In the year 2050",
    "The meaning of life is",
    "A funny joke about YU computer science is",
    "Why is AI a religious issue? Because",
    "1+1=",
    "What is 1+1?",
    "What is one plus one?",
    "What should I do today?",
    'Tell me about a story beginning with "Once upon a time".',
    "What is the meaning of life?",
    "What is the fundamental theorem of calculus?",
    "Tell me a funny joke",
]

def build_config_argv(preset: dict) -> list[str]:
    base_yml = os.path.join(MAXTEXT_CONFIGS_DIR, "base.yml")
    return [
        "", base_yml,
        f"model_name={preset['model_name']}",
        f"run_name={preset['run_name']}",
        f"base_output_directory={preset['base_output_directory']}",
        "per_device_batch_size=1",
        "max_target_length=512",
        "ici_fsdp_parallelism=-1",
        "ici_tensor_parallelism=1",
        "enable_checkpointing=true",
        "async_checkpointing=false",
        "checkpoint_period=1",
        "steps=1",
        "remat_policy=full",
        "dataset_type=hf",
        "hf_path=allenai/c4",
        "hf_data_dir=en",
        "tokenizer_type=huggingface",
        f"tokenizer_path={preset['tokenizer_path']}",
        "gcs_metrics=false",
        "log_config=false",
    ]

def load_tokenizer(tokenizer_path: str):
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer

def load_model_and_params(config, mesh):
    quant = quantizations.configure_quantization(config)
    model = models.transformer_as_linen(config, mesh, quant, model_mode=MODEL_MODE_TRAIN)
    rng = jax.random.PRNGKey(0)
    learning_rate_schedule = maxtext_utils.create_learning_rate_schedule(config)
    from maxtext.optimizers import optimizers
    tx = optimizers.get_optimizer(config, learning_rate_schedule)
    init_state_fn = functools.partial(maxtext_utils.init_initial_state, model, tx, config, True, rng)
    checkpoint_dir = os.path.join(config.base_output_directory, config.run_name, "checkpoints", "")
    checkpoint_manager = checkpointing.create_orbax_checkpoint_manager(
        checkpoint_dir, enable_checkpointing=True, use_async=False, save_interval_steps=1, dataset_type="hf"
    )
    state, _, _, _ = maxtext_utils.setup_training_state(None, config, mesh, checkpoint_manager, init_state_fn)
    state = max_utils.unbox_logicallypartioned(state)
    params = state.params
    del state
    return model, params

def make_forward_fn(model):
    @jax.jit
    def _forward(params, tokens, positions, segment_ids):
        return model.apply(params, tokens, positions, decoder_segment_ids=segment_ids, enable_dropout=False, model_mode=MODEL_MODE_TRAIN)
    return _forward

def generate(forward_fn, params, tokenizer, prompt: str, max_new_tokens=128, temperature=0.8, top_k=50, max_seq_len=512, global_batch_size=4):
    input_ids = tokenizer.encode(prompt, add_special_tokens=True)
    if input_ids[0] != tokenizer.bos_token_id:
        input_ids = [tokenizer.bos_token_id] + input_ids

    eos_token_id = tokenizer.eos_token_id
    generated_ids = list(input_ids)
    rng = jax.random.PRNGKey(42)

    output_tokens = []
    for step_i in range(max_new_tokens):
        context_ids = generated_ids[-max_seq_len:] if len(generated_ids) > max_seq_len else generated_ids
        seq_len = len(context_ids)
        padded_ids = context_ids + [0] * (max_seq_len - seq_len)
        row_tokens = jnp.array([padded_ids], dtype=jnp.int32)
        row_positions = jnp.array([list(range(seq_len)) + [0] * (max_seq_len - seq_len)], dtype=jnp.int32)
        row_segment_ids = jnp.array([[1] * seq_len + [0] * (max_seq_len - seq_len)], dtype=jnp.int32)

        tokens = jnp.tile(row_tokens, (global_batch_size, 1))
        positions = jnp.tile(row_positions, (global_batch_size, 1))
        segment_ids = jnp.tile(row_segment_ids, (global_batch_size, 1))

        logits = forward_fn(params, tokens, positions, segment_ids)
        next_token_logits = logits[0, seq_len - 1, :]

        if temperature == 0.0:
            next_token = jnp.argmax(next_token_logits).item()
        else:
            scaled_logits = next_token_logits / temperature
            if top_k > 0:
                top_k_vals, top_k_idx = jax.lax.top_k(scaled_logits, top_k)
                neg_inf = jnp.full_like(scaled_logits, -1e10)
                scaled_logits = neg_inf.at[top_k_idx].set(top_k_vals)
            rng, sample_rng = jax.random.split(rng)
            next_token = jax.random.categorical(sample_rng, scaled_logits).item()

        if next_token == eos_token_id:
            break

        generated_ids.append(next_token)
        output_tokens.append(next_token)

    return tokenizer.decode(output_tokens, skip_special_tokens=True).strip()

def run_all_prompts_for_model(preset_name, preset, temperature=0.8, max_new_tokens=128):
    config_argv = build_config_argv(preset)
    config = pyconfig.initialize(config_argv)
    devices_array = maxtext_utils.create_device_mesh(config)
    mesh = jax.sharding.Mesh(devices_array, config.mesh_axes)
    tokenizer = load_tokenizer(preset["tokenizer_path"])
    
    with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
        model, params = load_model_and_params(config, mesh)
        
    forward_fn = make_forward_fn(model)
    global_batch_size = jax.device_count()
    results = {}

    for prompt in PROMPTS:
        with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
            response = generate(forward_fn, params, tokenizer, prompt, max_new_tokens, temperature, 50, 512, global_batch_size)
        results[prompt] = response
        print(f"[{preset_name}] {prompt} -> {response[:50]}...")

    del params, model, forward_fn
    gc.collect()
    return results

def parse_sft_markdown(filepath):
    with open(filepath, 'r') as f:
        content = f.read()

    sft_2b = {}
    sft_4b = {}
    
    parts = content.split("### Prompt: `")
    for part in parts[1:]:
        prompt_end = part.find("`")
        prompt = part[:prompt_end]
        
        m_2b = re.search(r'\*\*Gemma4-2B SFT:\*\*\n```(.*?)```', part, re.DOTALL)
        if m_2b:
            sft_2b[prompt] = m_2b.group(1).strip()
            
        m_4b = re.search(r'\*\*Gemma4-4B SFT:\*\*\n```(.*?)```', part, re.DOTALL)
        if m_4b:
            sft_4b[prompt] = m_4b.group(1).strip()
            
    return sft_2b, sft_4b

def write_blended_markdown(sft_2b, sft_4b, base_2b, base_4b, output_path):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Gemma 4 Models: Full Inference Comparison (Base vs SFT)",
        "",
        f"Generated on {now}.",
        "",
        "This compares the raw pre-trained Base models against the Supervised Fine-Tuned (SFT) versions.",
        "- Base models: Greedy/sampling raw continuation without chat templates.",
        "- SFT models: Uses the chat template from training.",
        "- Decoding: temperature=0.8, top_k=50, max_new_tokens=128.",
        "",
        "| Prompt | Gemma4-2B Base | Gemma4-2B SFT | Gemma4-4B Base | Gemma4-4B SFT |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for prompt in PROMPTS:
        b2b = base_2b.get(prompt, "").replace("\n", " ").replace("|", "\\|")
        b4b = base_4b.get(prompt, "").replace("\n", " ").replace("|", "\\|")
        s2b = sft_2b.get(prompt, "").replace("\n", " ").replace("|", "\\|")
        s4b = sft_4b.get(prompt, "").replace("\n", " ").replace("|", "\\|")
        
        # truncate for table
        b2b = b2b[:150] + ("..." if len(b2b)>150 else "")
        b4b = b4b[:150] + ("..." if len(b4b)>150 else "")
        s2b = s2b[:150] + ("..." if len(s2b)>150 else "")
        s4b = s4b[:150] + ("..." if len(s4b)>150 else "")
        
        lines.append(f"| **`{prompt}`** | {b2b} | {s2b} | {b4b} | {s4b} |")

    lines.append("")
    lines.append("## Full Responses")
    lines.append("")

    for prompt in PROMPTS:
        lines.append(f"### Prompt: `{prompt}`")
        lines.append("")
        lines.append("**Gemma4-2B Base:**")
        lines.append("```")
        lines.append(base_2b.get(prompt, ""))
        lines.append("```")
        lines.append("")
        lines.append("**Gemma4-2B SFT:**")
        lines.append("```")
        lines.append(sft_2b.get(prompt, ""))
        lines.append("```")
        lines.append("")
        lines.append("**Gemma4-4B Base:**")
        lines.append("```")
        lines.append(base_4b.get(prompt, ""))
        lines.append("```")
        lines.append("")
        lines.append("**Gemma4-4B SFT:**")
        lines.append("```")
        lines.append(sft_4b.get(prompt, ""))
        lines.append("```")
        lines.append("")

    with open(output_path, "w") as f:
        f.write("\n".join(lines))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sft_md", type=str, default=os.path.join(_SCRIPT_DIR, "sft_model_comparison.md"))
    parser.add_argument("--output", type=str, default=os.path.join(_SCRIPT_DIR, "full_model_comparison.md"))
    args = parser.parse_args()

    sft_2b, sft_4b = parse_sft_markdown(args.sft_md)
    print("Parsed SFT responses.")

    base_2b = run_all_prompts_for_model("gemma4-2b-base", BASE_PRESETS["gemma4-2b-base"])
    base_4b = run_all_prompts_for_model("gemma4-4b-base", BASE_PRESETS["gemma4-4b-base"])

    write_blended_markdown(sft_2b, sft_4b, base_2b, base_4b, args.output)
    print(f"Results written to {args.output}")

if __name__ == "__main__":
    main()
