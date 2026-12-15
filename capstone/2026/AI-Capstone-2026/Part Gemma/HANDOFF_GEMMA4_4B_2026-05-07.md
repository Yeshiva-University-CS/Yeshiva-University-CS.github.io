# Gemma 4 4B Model — Extended Pretraining and Evaluation Handoff

Date: 2026-05-07

## Overview

Over the past few days, we evaluated the performance of both our Gemma4-2B and Gemma4-4B models post-Supervised Fine-Tuning (SFT). After rigorous inference benchmarking against raw pre-trained base checkpoints, we concluded that the SFT process successfully taught the models the *structure* and *format* of conversational instruction-following. However, the models heavily hallucinated and frequently fell into repetitive token loops.

We traced the root cause to insufficient pretraining data. The 4B model had only been trained on ~368 million tokens across 180,000 steps with a global batch size of 4 (1 per device).

Today, we officially **resumed** pretraining for the 4B model to resolve these issues.

## What Was Done Today

1. **Evaluated SFT vs Base Models**: Generated a comprehensive 17-prompt comparison (`full_model_comparison.md`) confirming that while SFT teaches the chat template structure, the 4B model suffers from severe hallucinations and token loops due to lack of pretraining data (only 368M tokens seen).
2. **Reformatted Comparison Outputs**: Fixed markdown tables in the SFT and Base comparison docs to use readable blockquotes instead of horizontally constrained columns.
3. **Modified Pretraining Script**: Added `EXTRA_ARGS` parsing to `maxtext-main/src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh` to support dynamic MaxText flags.
4. **Resumed 4B Pretraining**: Launched the 4B pretraining run to continue from step 180,000 for an additional 60,000 steps with `gradient_accumulation_steps=16`.

---

## Exact Launch Command

The pretraining job was relaunched using the same base output directory and run name as the original April 29th run so that it successfully resumes checkpoint `180000`.

```bash
cd /home/Zacha/capstone/AI-Capstone-2026/maxtext-main && \
source /home/Zacha/capstone/AI-Capstone-2026/.venv/bin/activate && \
nohup bash src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh \
  OUTPUT_PATH=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain \
  RUN_NAME=gemma4_4b_c4_hf_pretrain_2026-04-29-16-49 \
  STEPS=240000 \
  EXTRA_ARGS="gradient_accumulation_steps=16" \
  > /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_4b.log 2>&1 &
```

### Monitor progress

```bash
tail -f /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_4b.log
```

### TensorBoard

```bash
tensorboard --logdir=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain
```

---

## Training Parameters (Extended Run)

| Parameter | Value |
|-----------|-------|
| model_name | gemma4-4b |
| Params | 5.098B |
| Resumed Checkpoint | `checkpoints/179999` |
| Target Steps | 240,000 (+60,000 new steps) |
| Sequence length | 512 |
| Per-device batch | 1 |
| Gradient Accumulation | 16 |
| Effective Global Batch | 64 |
| Tokens Per Step | 32,768 |
| Total New Tokens | ~1.96 Billion |

### Actual training time (estimated)

Due to `gradient_accumulation_steps=16`, step time has increased from ~0.48s to ~7.5s.
60,000 steps × ~7.5 s ≈ **~5.2 days**.

### Why Gradient Accumulation is Necessary (Intuition)

While step time increases by ~15x, this is required to fix the 4B model's hallucinations and repetitive loops:
1. **Effective Batch Size (Solving Noisy Gradients)**: Without gradient accumulation, the global batch size was 4 (1 per device × 4 devices), which is too small for LLM pretraining and leads to erratic, unstable learning. Accumulating gradients over 16 steps increases the **effective global batch size to 64**, resulting in smoother and more accurate weight updates.
2. **Data Volume**: A single step now does 16 times more work. Instead of ingesting ~122 Million tokens over 60,000 steps (with batch size 4), the model now ingests **~1.96 Billion tokens** in the same number of steps. We are trading time to feed the model 16x more knowledge per step.

---

## Files Created / Modified

| File | Description |
|------|-------------|
| `Part Gemma/full_model_comparison.md` | **NEW** — Formatted evaluation results containing both base and SFT generation outputs. |
| `Part Gemma/sft_model_comparison.md` | **UPDATED** — Overwritten with the full, cleanly formatted comparison outputs. |
| `reformat_markdown.py` | **NEW** — Python script used to reformat the comparison markdown tables into readable blockquotes. |
| `maxtext-main/src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh` | **UPDATED** — Added support for `EXTRA_ARGS`. |

---

## Next Steps After Training Completes

1. **Check TensorBoard** for the pretraining loss curve. We expect the loss to drop further as the model ingests the additional ~2 billion tokens.
2. **Re-Run SFT**: The current SFT run was based on the step 180,000 checkpoint. Once the pretraining hits step 240,000, we must launch a *new* SFT job targeting the `239999` checkpoint.
3. **Evaluation Re-Run**: Execute the `inference_sft.py` benchmark again to compare the new SFT model against the old SFT model to confirm that the hallucination and token-looping issues have been resolved.
