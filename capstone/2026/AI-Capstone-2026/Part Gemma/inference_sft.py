#!/usr/bin/env python3
"""
Gemma 4 SFT Inference — Run comparison prompts on both 2B and 4B SFT models
============================================================================

Loads each SFT checkpoint, runs all prompts from the base_model_comparison doc,
and writes the results to  Part Gemma/sft_model_comparison.md

Usage:
    python3 "Part Gemma/inference_sft.py"

IMPORTANT:
    The TPU can only be used by ONE process at a time.
    Make sure no training job is running before launching this script.

Environment:
    source /home/Zacha/capstone/AI-Capstone-2026/.venv/bin/activate
"""

import argparse
import datetime
import os
import sys
import functools
import gc

# ── Make sure MaxText is importable ──────────────────────────────────────────
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_WORKSPACE = os.path.dirname(_SCRIPT_DIR)
_MAXTEXT_SRC = os.path.join(_WORKSPACE, "maxtext-main", "src")
if _MAXTEXT_SRC not in sys.path:
    sys.path.insert(0, _MAXTEXT_SRC)

os.environ.setdefault(
    "MAXTEXT_REPO_ROOT",
    os.path.join(_WORKSPACE, "maxtext-main"),
)

# Suppress noisy TF/JAX/MaxText logging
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
import numpy as np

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
# SFT Model Presets
# ──────────────────────────────────────────────────────────────────────────────

SFT_PRESETS = {
    "gemma4-2b-sft": {
        "model_name": "gemma4-2b",
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-sft",
        "run_name": "gemma4_2b_sft_2026-05-07",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "2B SFT — 10K steps on 100K SFT mixture",
    },
    "gemma4-4b-sft": {
        "model_name": "gemma4-4b",
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-sft",
        "run_name": "gemma4_4b_sft_2026-05-06",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "4B SFT — 10K steps on 100K SFT mixture",
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# Prompts (from base_model_comparison.md)
# ──────────────────────────────────────────────────────────────────────────────

PROMPTS = [
    # Original base-model comparison prompts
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
    # New instruction-style prompts
    "What is 1+1?",
    "What is one plus one?",
    "What should I do today?",
    'Tell me about a story beginning with "Once upon a time".',
    "What is the meaning of life?",
    "What is the fundamental theorem of calculus?",
    "Tell me a funny joke",
]

# Chat template matching the SFT training config
CHAT_TEMPLATE = "{{ bos_token }}{% for message in messages %}<|turn>{{ message['role'] }}\n{{ message['content'] }}<turn|>\n{% endfor %}{% if add_generation_prompt %}<|turn>assistant\n{% endif %}"


# ──────────────────────────────────────────────────────────────────────────────
# Config Construction
# ──────────────────────────────────────────────────────────────────────────────

def build_config_argv(preset: dict) -> list[str]:
    """Build the argv list that pyconfig.initialize expects."""
    base_yml = os.path.join(MAXTEXT_CONFIGS_DIR, "base.yml")
    return [
        "",  # program name placeholder (consumed by absl)
        base_yml,
        f"model_name={preset['model_name']}",
        f"run_name={preset['run_name']}",
        f"base_output_directory={preset['base_output_directory']}",
        # Inference-specific overrides
        "per_device_batch_size=1",
        "max_target_length=512",
        "ici_fsdp_parallelism=-1",
        "ici_tensor_parallelism=1",
        # Checkpointing — we only need to *read*, so disable writes
        "enable_checkpointing=true",
        "async_checkpointing=false",
        "checkpoint_period=1",
        "steps=1",
        "remat_policy=full",
        # Dataset config (needed for pyconfig init, not actually used)
        "dataset_type=hf",
        "hf_path=allenai/c4",
        "hf_data_dir=en",
        "tokenizer_type=huggingface",
        f"tokenizer_path={preset['tokenizer_path']}",
        "gcs_metrics=false",
        "log_config=false",
    ]


# ──────────────────────────────────────────────────────────────────────────────
# Tokenizer
# ──────────────────────────────────────────────────────────────────────────────

def load_tokenizer(tokenizer_path: str):
    """Load a HuggingFace tokenizer."""
    print(f"  Tokenizer: {tokenizer_path}")
    tokenizer = AutoTokenizer.from_pretrained(
        tokenizer_path, trust_remote_code=True
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer


# ──────────────────────────────────────────────────────────────────────────────
# Model + Checkpoint Loading
# ──────────────────────────────────────────────────────────────────────────────

def load_model_and_params(config, mesh):
    """Build the Linen model and restore the training checkpoint from GCS."""
    quant = quantizations.configure_quantization(config)
    model = models.transformer_as_linen(
        config, mesh, quant, model_mode=MODEL_MODE_TRAIN
    )

    rng = jax.random.PRNGKey(0)
    learning_rate_schedule = maxtext_utils.create_learning_rate_schedule(config)

    from maxtext.optimizers import optimizers
    tx = optimizers.get_optimizer(config, learning_rate_schedule)

    init_state_fn = functools.partial(
        maxtext_utils.init_initial_state, model, tx, config, True, rng
    )

    checkpoint_dir = os.path.join(
        config.base_output_directory, config.run_name, "checkpoints", ""
    )
    print(f"  Checkpoint dir: {checkpoint_dir}")

    checkpoint_manager = checkpointing.create_orbax_checkpoint_manager(
        checkpoint_dir,
        enable_checkpointing=True,
        use_async=False,
        save_interval_steps=1,
        dataset_type="hf",
    )

    latest = checkpoint_manager.latest_step()
    print(f"  Latest checkpoint step: {latest}")

    state, _, _, _ = maxtext_utils.setup_training_state(
        None, config, mesh, checkpoint_manager, init_state_fn
    )
    state = max_utils.unbox_logicallypartioned(state)

    step = int(state.step)
    num_params = max_utils.calculate_num_params_from_pytree(state.params)
    print(f"  Restored step: {step}")
    print(f"  Parameters:    {num_params / 1e9:.3f}B")

    params = state.params
    del state
    return model, params


# ──────────────────────────────────────────────────────────────────────────────
# Forward Pass (JIT-compiled)
# ──────────────────────────────────────────────────────────────────────────────

def make_forward_fn(model):
    @jax.jit
    def _forward(params, tokens, positions, segment_ids):
        logits = model.apply(
            params,
            tokens,
            positions,
            decoder_segment_ids=segment_ids,
            enable_dropout=False,
            model_mode=MODEL_MODE_TRAIN,
        )
        return logits
    return _forward


# ──────────────────────────────────────────────────────────────────────────────
# Text Generation
# ──────────────────────────────────────────────────────────────────────────────

def format_chat_prompt(tokenizer, prompt: str) -> list[int]:
    """Format a prompt as a chat message and tokenize it.

    Uses the same chat template that was used during SFT training,
    wrapping the prompt as a user message with a generation prompt
    for the assistant turn.
    """
    messages = [{"role": "user", "content": prompt}]

    # Apply the chat template
    formatted = tokenizer.apply_chat_template(
        messages,
        chat_template=CHAT_TEMPLATE,
        tokenize=False,
        add_generation_prompt=True,
    )

    # Tokenize
    input_ids = tokenizer.encode(formatted, add_special_tokens=False)

    # Ensure bos is present at the start
    if input_ids[0] != tokenizer.bos_token_id:
        input_ids = [tokenizer.bos_token_id] + input_ids

    return input_ids


def generate(
    forward_fn,
    params,
    tokenizer,
    prompt: str,
    max_new_tokens: int = 128,
    temperature: float = 0.8,
    top_k: int = 50,
    max_seq_len: int = 512,
    global_batch_size: int = 4,
    use_chat_template: bool = True,
):
    """Autoregressive text generation with optional chat template formatting."""

    if use_chat_template:
        input_ids = format_chat_prompt(tokenizer, prompt)
    else:
        input_ids = tokenizer.encode(prompt, add_special_tokens=True)
        if input_ids[0] != tokenizer.bos_token_id:
            input_ids = [tokenizer.bos_token_id] + input_ids

    prompt_len = len(input_ids)
    print(
        f"\n  Prompt tokens ({prompt_len}): "
        f"{input_ids[:20]}{'...' if prompt_len > 20 else ''}"
    )

    eos_token_id = tokenizer.eos_token_id
    # Also look for the turn-end token <turn|> as a stop signal
    turn_end_id = tokenizer.convert_tokens_to_ids("<turn|>")

    generated_ids = list(input_ids)
    rng = jax.random.PRNGKey(42)

    strategy = (
        "greedy"
        if temperature == 0.0
        else f"sampling (T={temperature}, top_k={top_k})"
    )
    print(f"  Max new tokens: {max_new_tokens}")
    print(f"  Strategy:       {strategy}")
    print("-" * 60)

    output_tokens = []

    for step_i in range(max_new_tokens):
        if len(generated_ids) > max_seq_len:
            context_ids = generated_ids[-max_seq_len:]
        else:
            context_ids = generated_ids

        seq_len = len(context_ids)

        padded_ids = context_ids + [0] * (max_seq_len - seq_len)
        row_tokens = jnp.array([padded_ids], dtype=jnp.int32)
        row_positions = jnp.array(
            [list(range(seq_len)) + [0] * (max_seq_len - seq_len)],
            dtype=jnp.int32,
        )
        row_segment_ids = jnp.array(
            [[1] * seq_len + [0] * (max_seq_len - seq_len)],
            dtype=jnp.int32,
        )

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
            print(f"\n[EOS at step {step_i + 1}]")
            break

        if turn_end_id is not None and next_token == turn_end_id:
            print(f"\n[Turn-end at step {step_i + 1}]")
            break

        generated_ids.append(next_token)
        output_tokens.append(next_token)

        token_text = tokenizer.decode([next_token])
        print(token_text, end="", flush=True)

    print("\n" + "-" * 60)

    # Decode only the generated portion (after the prompt)
    response_text = tokenizer.decode(output_tokens, skip_special_tokens=True).strip()
    return response_text


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def run_all_prompts_for_model(preset_name, preset, temperature=0.8, max_new_tokens=128):
    """Load a model and run all prompts. Returns dict of {prompt: response}."""
    print("\n" + "=" * 70)
    print(f"  Loading: {preset_name} — {preset['description']}")
    print("=" * 70)

    config_argv = build_config_argv(preset)
    config = pyconfig.initialize(config_argv)

    print(f"  JAX devices: {jax.device_count()} ({jax.devices()[0].platform})")

    devices_array = maxtext_utils.create_device_mesh(config)
    mesh = jax.sharding.Mesh(devices_array, config.mesh_axes)
    print(f"  Mesh shape: {mesh.shape}")

    tokenizer = load_tokenizer(preset["tokenizer_path"])

    print(f"\n  Loading model and checkpoint from GCS...")
    with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
        model, params = load_model_and_params(config, mesh)

    print(f"\n  Compiling forward function...")
    forward_fn = make_forward_fn(model)

    global_batch_size = jax.device_count()
    results = {}

    for prompt in PROMPTS:
        print(f"\n{'=' * 60}")
        print(f"  PROMPT: {prompt}")
        print(f"{'=' * 60}")

        with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
            response = generate(
                forward_fn=forward_fn,
                params=params,
                tokenizer=tokenizer,
                prompt=prompt,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_k=50,
                max_seq_len=512,
                global_batch_size=global_batch_size,
                use_chat_template=True,
            )

        results[prompt] = response
        print(f"\n  RESPONSE: {response[:200]}")

    # Clean up to free TPU memory before loading next model
    del params, model, forward_fn
    gc.collect()

    return results


def write_results(results_2b, results_4b, output_path):
    """Write comparison results to a markdown file."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = [
        "# Gemma 4 SFT Models: Inference Comparison",
        "",
        f"Generated on {now} using `inference_sft.py`.",
        "",
        "Both models were fine-tuned for 10,000 steps on a 100K-row SFT mixture dataset.",
        "Prompts are formatted using the same chat template used during SFT training.",
        "Decoding uses temperature=0.8, top_k=50, max_new_tokens=128.",
        "",
        "| Prompt | Gemma4-2B SFT | Gemma4-4B SFT |",
        "| :--- | :--- | :--- |",
    ]

    for prompt in PROMPTS:
        r2b = results_2b.get(prompt, "[error]").replace("\n", " ").replace("|", "\\|")
        r4b = results_4b.get(prompt, "[error]").replace("\n", " ").replace("|", "\\|")
        # Truncate very long responses for the table
        if len(r2b) > 300:
            r2b = r2b[:300] + "..."
        if len(r4b) > 300:
            r4b = r4b[:300] + "..."
        lines.append(f"| **`{prompt}`** | {r2b} | {r4b} |")

    lines.append("")
    lines.append("## Full Responses")
    lines.append("")

    for prompt in PROMPTS:
        lines.append(f"### Prompt: `{prompt}`")
        lines.append("")
        lines.append("**Gemma4-2B SFT:**")
        lines.append("```")
        lines.append(results_2b.get(prompt, "[error]"))
        lines.append("```")
        lines.append("")
        lines.append("**Gemma4-4B SFT:**")
        lines.append("```")
        lines.append(results_4b.get(prompt, "[error]"))
        lines.append("```")
        lines.append("")

    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    print(f"\n{'=' * 70}")
    print(f"  Results written to: {output_path}")
    print(f"{'=' * 70}")


def main():
    parser = argparse.ArgumentParser(
        description="Run SFT inference comparison on both 2B and 4B models.",
    )
    parser.add_argument(
        "--temperature", type=float, default=0.8,
        help="Sampling temperature (default: 0.8).",
    )
    parser.add_argument(
        "--max_new_tokens", type=int, default=128,
        help="Max tokens to generate per prompt (default: 128).",
    )
    parser.add_argument(
        "--output", type=str,
        default=os.path.join(_SCRIPT_DIR, "sft_model_comparison.md"),
        help="Output file path.",
    )
    parser.add_argument(
        "--model", type=str, default=None,
        choices=list(SFT_PRESETS.keys()),
        help="Run only one model (default: run both).",
    )
    args = parser.parse_args()

    print("=" * 70)
    print("  Gemma 4 SFT Inference Comparison")
    print(f"  Temperature: {args.temperature}")
    print(f"  Max tokens:  {args.max_new_tokens}")
    print(f"  Output:      {args.output}")
    print("=" * 70)

    if args.model:
        # Run single model
        preset = SFT_PRESETS[args.model]
        results = run_all_prompts_for_model(
            args.model, preset, args.temperature, args.max_new_tokens
        )
        if "2b" in args.model:
            write_results(results, {p: "[not run]" for p in PROMPTS}, args.output)
        else:
            write_results({p: "[not run]" for p in PROMPTS}, results, args.output)
    else:
        # Run both models sequentially
        results_2b = run_all_prompts_for_model(
            "gemma4-2b-sft", SFT_PRESETS["gemma4-2b-sft"],
            args.temperature, args.max_new_tokens,
        )

        results_4b = run_all_prompts_for_model(
            "gemma4-4b-sft", SFT_PRESETS["gemma4-4b-sft"],
            args.temperature, args.max_new_tokens,
        )

        write_results(results_2b, results_4b, args.output)

    print("\nDone!")


if __name__ == "__main__":
    main()
