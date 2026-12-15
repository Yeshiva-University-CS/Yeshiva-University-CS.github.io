#!/usr/bin/env python3
"""
Gemma 4 Inference Script — Text Completion
============================================

Loads a trained Gemma 4 checkpoint from a MaxText training run and performs
autoregressive text completion.  Given a prompt, the model generates tokens
one-at-a-time (greedy or temperature-sampled) until it hits the max length
or an EOS token.

Usage (from the repo root):

    # Default: 2B model, greedy decoding
    python3 "Part Gemma/inference.py" \\
        --prompt "The meaning of life is"

    # 4B model (once training completes)
    python3 "Part Gemma/inference.py" \\
        --model gemma4-4b \\
        --prompt "The quick brown fox"

    # Sampling with temperature
    python3 "Part Gemma/inference.py" \\
        --prompt "Once upon a time" \\
        --max_new_tokens 128 \\
        --temperature 0.8

    # Interactive mode
    python3 "Part Gemma/inference.py" --interactive

IMPORTANT:
    The TPU can only be used by ONE process at a time. If training is still
    running, you'll get "The TPU is already in use by process with pid ...".
    Wait for training to finish or kill it first:
        kill $(ps aux | grep 'gemma4' | grep python3 | awk '{print $2}')

Environment:
    Activate the project venv first:
        source /home/Zacha/capstone/AI-Capstone-2026/.venv/bin/activate
    PYTHONPATH must include the MaxText src directory:
        export PYTHONPATH=/home/Zacha/capstone/AI-Capstone-2026/maxtext-main/src
"""

import argparse
import os
import sys
import functools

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
# Model Presets
# ──────────────────────────────────────────────────────────────────────────────
# Each preset maps to a completed training run on GCS.  To switch models,
# just pass --model gemma4-2b or --model gemma4-4b.

MODEL_PRESETS = {
    "gemma4-2b": {
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain",
        "run_name": "gemma4_2b_c4_hf_pretrain_2026-04-28-17-09",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "2.039B params, 77K steps on C4 (completed Apr 28)",
    },
    "gemma4-4b": {
        "base_output_directory": "gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain",
        "run_name": "gemma4_4b_c4_hf_pretrain_2026-04-29-16-49",
        "tokenizer_path": "google/gemma-4-26b-a4b-it",
        "description": "5.098B params, 180K steps on C4 (completed Apr 30)",
    },
}


# ──────────────────────────────────────────────────────────────────────────────
# Config Construction
# ──────────────────────────────────────────────────────────────────────────────

def build_config_argv(model_name: str, preset: dict) -> list[str]:
    """Build the argv list that pyconfig.initialize expects."""
    base_yml = os.path.join(MAXTEXT_CONFIGS_DIR, "base.yml")
    return [
        "",  # program name placeholder (consumed by absl)
        base_yml,
        f"model_name={model_name}",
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
    """
    Build the Linen model and restore the training checkpoint from GCS.

    Returns (model, params) where params is the weight dict (no optimizer state).
    """
    # 1. Build the model architecture
    quant = quantizations.configure_quantization(config)
    model = models.transformer_as_linen(
        config, mesh, quant, model_mode=MODEL_MODE_TRAIN
    )

    # 2. Build an init function so Orbax knows the pytree shape to restore into
    rng = jax.random.PRNGKey(0)
    learning_rate_schedule = maxtext_utils.create_learning_rate_schedule(config)

    from maxtext.optimizers import optimizers
    tx = optimizers.get_optimizer(config, learning_rate_schedule)

    init_state_fn = functools.partial(
        maxtext_utils.init_initial_state, model, tx, config, True, rng
    )

    # 3. Point the checkpoint manager at the training run's checkpoint dir
    #    MaxText constructs this as: base_output_directory / run_name / checkpoints /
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

    # 4. Restore the full training state (params + optimizer)
    state, _, _, _ = maxtext_utils.setup_training_state(
        None, config, mesh, checkpoint_manager, init_state_fn
    )
    state = max_utils.unbox_logicallypartioned(state)

    step = int(state.step)
    num_params = max_utils.calculate_num_params_from_pytree(state.params)
    print(f"  Restored step: {step}")
    print(f"  Parameters:    {num_params / 1e9:.3f}B")

    # 5. Extract just the params (discard optimizer state to free memory)
    params = state.params
    del state  # free optimizer state

    return model, params


# ──────────────────────────────────────────────────────────────────────────────
# Forward Pass (JIT-compiled)
# ──────────────────────────────────────────────────────────────────────────────

def make_forward_fn(model):
    """
    Create a JIT-compiled forward function that captures `model` in a closure.

    This avoids passing model.apply as a traced JAX argument, which would fail
    because model.apply is a Python object JAX cannot trace through.

    Returns a function: forward(params, tokens, positions, segment_ids) -> logits
    """

    @jax.jit
    def _forward(params, tokens, positions, segment_ids):
        """
        Single forward pass.  Returns logits of shape [batch, seq_len, vocab].

        We use model_mode=MODEL_MODE_TRAIN (not autoregressive) because we're
        doing full-sequence forward passes (no KV cache).  Dropout is disabled
        via enable_dropout=False.
        """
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

def generate(
    forward_fn,
    params,
    tokenizer,
    prompt: str,
    max_new_tokens: int = 64,
    temperature: float = 0.0,
    top_k: int = 50,
    max_seq_len: int = 512,
    global_batch_size: int = 4,
):
    """
    Autoregressive text generation.

    At each step we feed the full sequence into the model, extract the logits
    at the last real token position, and either argmax (greedy) or sample the
    next token.

    Note: Flash attention requires batch_dim >= num_fsdp_devices. We tile
    the single input across `global_batch_size` slots and use slot 0's output.

    Args:
        forward_fn:       JIT-compiled forward function.
        params:           Model weight dict.
        tokenizer:        HuggingFace tokenizer.
        prompt:         Text prompt to complete.
        max_new_tokens: Max tokens to generate.
        temperature:    0.0 = greedy, >0 = sampling.
        top_k:          Top-K filtering (only when temperature > 0).
        max_seq_len:    Must match config max_target_length (512).

    Returns:
        The full output string (prompt + generated text).
    """
    # Encode the prompt
    input_ids = tokenizer.encode(prompt, add_special_tokens=True)
    if input_ids[0] != tokenizer.bos_token_id:
        input_ids = [tokenizer.bos_token_id] + input_ids
        
    print(
        f"\n  Prompt tokens ({len(input_ids)}): "
        f"{input_ids[:20]}{'...' if len(input_ids) > 20 else ''}"
    )

    eos_token_id = tokenizer.eos_token_id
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

    for step_i in range(max_new_tokens):
        # Truncate to max_seq_len (keep the most recent tokens)
        if len(generated_ids) > max_seq_len:
            context_ids = generated_ids[-max_seq_len:]
        else:
            context_ids = generated_ids

        seq_len = len(context_ids)

        # Build padded input arrays — single row first, then tile to global_batch_size
        padded_ids = context_ids + [0] * (max_seq_len - seq_len)
        row_tokens = jnp.array([padded_ids], dtype=jnp.int32)

        # Positions: 0..seq_len-1 for real tokens, 0 for padding
        row_positions = jnp.array(
            [list(range(seq_len)) + [0] * (max_seq_len - seq_len)],
            dtype=jnp.int32,
        )

        # Segment IDs: 1 for real tokens, 0 for padding
        # This tells the attention mask to ignore padding positions
        row_segment_ids = jnp.array(
            [[1] * seq_len + [0] * (max_seq_len - seq_len)],
            dtype=jnp.int32,
        )

        # Tile across batch dimension (flash attention requires batch >= num_fsdp_devices)
        tokens = jnp.tile(row_tokens, (global_batch_size, 1))
        positions = jnp.tile(row_positions, (global_batch_size, 1))
        segment_ids = jnp.tile(row_segment_ids, (global_batch_size, 1))

        # Forward pass (JIT-compiled)
        logits = forward_fn(params, tokens, positions, segment_ids)

        # Extract logits from batch slot 0 at the last real token position
        next_token_logits = logits[0, seq_len - 1, :]

        if temperature == 0.0:
            # Greedy decoding
            next_token = jnp.argmax(next_token_logits).item()
        else:
            # Temperature-scaled sampling with top-k filtering
            scaled_logits = next_token_logits / temperature

            if top_k > 0:
                top_k_vals, top_k_idx = jax.lax.top_k(scaled_logits, top_k)
                neg_inf = jnp.full_like(scaled_logits, -1e10)
                scaled_logits = neg_inf.at[top_k_idx].set(top_k_vals)

            rng, sample_rng = jax.random.split(rng)
            next_token = jax.random.categorical(sample_rng, scaled_logits).item()

        # Stop on EOS
        if next_token == eos_token_id:
            print(f"\n[EOS at step {step_i + 1}]")
            break

        generated_ids.append(next_token)

        # Stream output
        token_text = tokenizer.decode([next_token])
        print(token_text, end="", flush=True)

    print("\n" + "-" * 60)

    return tokenizer.decode(generated_ids, skip_special_tokens=True)


# ──────────────────────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Run inference on a trained Gemma 4 MaxText checkpoint.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gemma4-2b",
        choices=list(MODEL_PRESETS.keys()),
        help="Model preset to use (default: gemma4-2b).",
    )
    parser.add_argument(
        "--prompt",
        type=str,
        default="The meaning of life is",
        help="Text prompt to complete.",
    )
    parser.add_argument(
        "--max_new_tokens",
        type=int,
        default=64,
        help="Maximum number of tokens to generate.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.8,
        help="Sampling temperature. 0.0 = greedy decoding.",
    )
    parser.add_argument(
        "--top_k",
        type=int,
        default=50,
        help="Top-K filtering for sampling (only when temperature > 0).",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Enter interactive mode after the first generation.",
    )
    args = parser.parse_args()

    # ── Resolve preset ──
    preset = MODEL_PRESETS[args.model]

    print("=" * 60)
    print(f"  Gemma 4 Inference")
    print(f"  Model:  {args.model} — {preset['description']}")
    print("=" * 60)

    # ── Config (must happen before any JAX calls — initializes jax.distributed) ──
    print(f"\n  Initializing MaxText config for '{args.model}'...")
    config_argv = build_config_argv(args.model, preset)
    config = pyconfig.initialize(config_argv)

    # ── JAX (safe to call after config init) ──
    print(f"  JAX devices: {jax.device_count()} ({jax.devices()[0].platform})")

    # ── Mesh ──
    devices_array = maxtext_utils.create_device_mesh(config)
    mesh = jax.sharding.Mesh(devices_array, config.mesh_axes)
    print(f"  Mesh shape: {mesh.shape}")

    # ── Tokenizer ──
    tokenizer = load_tokenizer(preset["tokenizer_path"])
    print(f"  Vocab size: {tokenizer.vocab_size}, EOS: {tokenizer.eos_token_id}")

    # ── Load model + checkpoint ──
    print(f"\n  Loading model and checkpoint from GCS...")
    with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
        model, params = load_model_and_params(config, mesh)

    # ── Compile forward function ──
    print(f"\n  Compiling forward function (first call will be slow)...")
    forward_fn = make_forward_fn(model)

    # ── Generate ──
    def run_generation(prompt_text):
        print(f"\n{'=' * 60}")
        print(f"  PROMPT: {prompt_text}")
        print(f"{'=' * 60}")

        # global_batch_size = per_device_batch * num_devices
        global_batch_size = jax.device_count()
        with mesh, nn_partitioning.axis_rules(config.logical_axis_rules):
            output = generate(
                forward_fn=forward_fn,
                params=params,
                tokenizer=tokenizer,
                prompt=prompt_text,
                max_new_tokens=args.max_new_tokens,
                temperature=args.temperature,
                top_k=args.top_k,
                max_seq_len=512,
                global_batch_size=global_batch_size,
            )

        print(f"\n{'=' * 60}")
        print(f"  FULL OUTPUT:")
        print(f"{'=' * 60}")
        print(output)
        return output

    if args.interactive:
        print(f"\n{'=' * 60}")
        print("  INTERACTIVE MODE")
        print("  Type a prompt and press Enter.  'quit' to exit.")
        print(f"{'=' * 60}")
        while True:
            try:
                user_input = input("\n>>> ")
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break
            cmd = user_input.strip().lower()
            if cmd in ("quit", "exit", "q"):
                print("Bye!")
                break
            if not user_input.strip():
                continue
            run_generation(user_input)
    elif args.prompt.lower() == "all":
        prompts = [
            "The capital of France is",
            "Once upon a time in a land far away",
            "The theory of relativity states that",
            "Artificial intelligence will",
            "The best way to learn a new language is",
            "In the year 2050",
            "The meaning of life is",
            "A funny joke about YU computer science is",
            "Why is AI a religious issue? Because"
        ]
        for p in prompts:
            run_generation(p)
    else:
        run_generation(args.prompt)


if __name__ == "__main__":
    main()
