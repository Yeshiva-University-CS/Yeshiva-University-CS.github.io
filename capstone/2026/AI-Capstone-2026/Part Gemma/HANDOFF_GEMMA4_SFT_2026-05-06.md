# Gemma 4 4B — SFT Post-Training Handoff

Date: 2026-05-06

## Overview

We have fully prepared the SFT (Supervised Fine-Tuning) pipeline for the Gemma 4 4B model.
A **2-step dry run succeeded** — config loads, dataset streams, checkpoint restores, model compiles.
The full 10,000-step run was **launched at 21:04 UTC on 2026-05-06** (PID 3289474, under `sudo`).
Actual training speed: **~0.938 s/step** → ETA **~2.5 hours** (~23:40 UTC).

## What Was Done Today

1. **Built a 100K SFT mixture dataset** and uploaded it as [`TeamClaude/sft-100k-mixture`](https://huggingface.co/datasets/TeamClaude/sft-100k-mixture) on HuggingFace (public, streaming-enabled).

2. **Fixed a critical chat template bug** — the Gemma4 IT tokenizer inserts `<|channel>thought` markers when `add_generation_prompt=True`, which breaks MaxText's SFT loss masking. We created a simplified chat template that's compatible.

3. **Created the SFT config** at `maxtext-main/src/maxtext/configs/post_train/gemma4_4b_sft.yml`.

4. **Created the model config** at `maxtext-main/src/maxtext/configs/models/gemma4-4b.yml` (was missing from Manny's workspace — copied from Zacha's).

5. **Validated with a 2-step dry run** (under sudo). All stages passed:
   - Config + pydantic validation ✅
   - Dataset streaming from HuggingFace ✅
   - Tokenizer + custom chat template ✅
   - Checkpoint restore (19 GB in ~10 seconds) ✅
   - Model compilation (5.098B params, 25.3 GB HBM) ✅

---

## Dataset: 100K SFT Mixture

| Source | Volume | Purpose |
|--------|--------|---------|
| `PrimeIntellect/SYNTHETIC-2-SFT-verified` | 60,000 rows (60%) | Reasoning, math, coding |
| `Magpie-Align/Magpie-Llama-3.1-Pro-300K-Filtered` | 30,000 rows (30%) | Multi-turn fluidity |
| `allenai/WildChat-4.8M` (non-toxic only) | 10,000 rows (10%) | Real-world prompts |

All rows normalized to OpenAI messages format: `[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]`

HuggingFace dataset: **`TeamClaude/sft-100k-mixture`** (column: `messages`)

---

## Exact Launch Command

**Run from Zacha's environment** to avoid permission issues with the TPU:

```bash
sudo nohup bash -c 'cd /home/manny/AI-Capstone-2026/AI-Capstone-2026/maxtext-main && \
  PYTHONPATH=/home/manny/AI-Capstone-2026/AI-Capstone-2026/maxtext-main/src \
  /home/Zacha/capstone/AI-Capstone-2026/.venv/bin/python3 \
  -m maxtext.trainers.pre_train.train \
  src/maxtext/configs/post_train/gemma4_4b_sft.yml \
  run_name=gemma4_4b_sft_2026-05-06 \
  base_output_directory=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-sft \
  hf_access_token=REDACTED \
  load_parameters_path=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain/gemma4_4b_c4_hf_pretrain_2026-04-29-16-49/checkpoints/179999/items/ \
  override_model_config=true \
  log_config=false' \
  > /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_sft.log 2>&1 &
echo "SFT PID: $!"
```

> **Important**: Must use `sudo nohup bash -c '...'` — `nohup` cannot handle inline `VAR=val command` syntax directly. The `sudo` is needed for JAX gRPC port binding on this TPU VM.

> **Important**: The `override_model_config=true` flag is needed because `model_name=gemma4-4b` is set in both the SFT config and the model YAML. Without it, pyconfig raises a conflict error.

### Monitor progress

```bash
tail -f /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_sft.log
```

### TensorBoard (if gcs_metrics is enabled)

```bash
tensorboard --logdir=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-sft
```

---

## Training Parameters

| Parameter | Value |
|-----------|-------|
| model_name | gemma4-4b |
| Params | 5.098B |
| Base checkpoint | `checkpoints/179999/items/` (pretrain step 179,999) |
| Steps | 10,000 |
| Learning rate | 2e-5 |
| Sequence length | 2048 |
| Per-device batch | 1 |
| Packing | Enabled |
| SFT masking | Completion-only |
| Checkpoint period | Every 1,000 steps |
| Max checkpoints | 3 (reduced from 10 to save ~400 GB GCS storage) |
| Remat policy | Full |
| FSDP parallelism | Auto (-1) |
| Tensor parallelism | 1 |

### Observed from dry-run

| Metric | Value |
|--------|-------|
| HBM usage | 25.3 / 30.75 GB (82%) |
| TFLOPs/step | 66.20 |
| Checkpoint load | ~10 seconds |

### Actual training time (measured)

Actual speed: **~0.938 s/step** at 2048 seq len (much faster than estimated).
10,000 steps × ~0.938 s ≈ **~2.5 hours** (started ~21:04 UTC, ETA ~23:40 UTC).

### Checkpoint schedule (at 1,000-step intervals)

Steps: 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000

Each checkpoint is ~57 GB (params + optimizer state). With `max_num_checkpoints_to_keep: 3`,
only the 3 most recent are retained. Peak storage: ~171 GB.

---

## Key Metrics to Watch

MaxText exports to TensorBoard automatically:

| Metric | What it means | What to expect |
|--------|---------------|----------------|
| `loss` | Training loss (completion tokens only) | Should drop from ~3-4 to ~1.5-2.0 |
| `lm_loss` | Language model loss | Same as loss for SFT |
| `perplexity` | e^loss | Should drop from ~30-50 to ~5-8 |
| `learning_rate` | Current LR | Should warm up then hold at 2e-5 |

---

## Chat Template Fix (Technical Detail)

The Gemma4 IT tokenizer's default chat template adds `<|channel>thought\n<channel|>` when `add_generation_prompt=True`, but doesn't include these tokens in complete assistant turns. This causes MaxText's `verify_chat_template_generation_prompt_logic()` to fail.

**Our fix**: Override the tokenizer's chat template with a simplified version in the SFT config YAML (`chat_template` field). This template uses the `<|turn>role\ncontent<turn|>\n` format without the thought channel, which passes the verification check.

The template:
```
{{ bos_token }}{% for message in messages %}<|turn>{{ message['role'] }}\n{{ message['content'] }}<turn|>\n{% endfor %}{% if add_generation_prompt %}<|turn>assistant\n{% endif %}
```

---

## Files Created / Modified

| File | Description |
|------|-------------|
| `maxtext-main/src/maxtext/configs/post_train/gemma4_4b_sft.yml` | **NEW** — SFT config inheriting from base.yml |
| `maxtext-main/src/maxtext/configs/models/gemma4-4b.yml` | **COPIED** from Zacha's workspace (was missing) |
| `maxtext-main/src/maxtext/configs/chat_templates/gemma4_sft.json` | **NEW** — chat template JSON (unused by final approach but kept for reference) |
| `Part Gemma/build_sft_mixture.py` | **NEW** — Script that built the 100K mixture dataset |
| `Part Gemma/run_sft.sh` | **NEW** — Simple launcher script |

---

## Next Steps After Training Completes

1. **Check TensorBoard** for loss curves — confirm loss decreased smoothly.

2. **Run inference** on the SFT checkpoint to test instruction following. The inference script will need to be updated to:
   - Load from the SFT checkpoint path instead of the pretrain checkpoint
   - Wrap prompts in the chat template: `<|turn>user\n{prompt}<turn|>\n<|turn>assistant\n`
   - Use the same tokenizer (`google/gemma-4-26b-a4b-it`)

3. **Upload the final model to HuggingFace** for team access.

---

## Troubleshooting

**"Permission denied"**: Make sure you're running as a user with access to the Zacha venv (`/home/Zacha/capstone/AI-Capstone-2026/.venv/bin/python3`).

**"Model config not found"**: The `models/gemma4-4b.yml` must exist at `src/maxtext/configs/models/gemma4-4b.yml`. We copied it there today.

**"Chat template generation prompt mismatch"**: This means the `chat_template` override in the SFT config isn't being applied. Verify the YAML file has the `chat_template:` field.

**Shape mismatch on restore**: If you see `Requested shape: (2048,) not compatible with stored shape: (2688,)`, it means the model config (`gemma4-4b.yml`) isn't being loaded — `base_emb_dim` is defaulting to 2048 instead of 2688. Fix: ensure `override_model_config=true` is passed.

**Segfault on JAX distributed init / "Failed to add port to server: [::]:8482"**: The JAX gRPC coordinator port 8482 is still held by a previous process (zombie socket). Fix:
```bash
sudo kill -9 <old_pid>          # kill the zombie
sudo fuser -k -9 8482/tcp       # force-free the port
# If ss still shows a listener with no PID, you must run the new
# training process under sudo so it can rebind the orphaned socket.
```

**`nohup` + env vars**: `nohup PYTHONPATH=... python3 ...` does NOT work — `nohup` tries to execute `PYTHONPATH=...` as a binary. Wrap in `nohup bash -c '...'` instead.
