# Gemma 4 MaxText Handoff

Date: 2026-04-22

## Overview

Today I validated the local MaxText setup for a Gemma 4-style pretraining workflow on this TPU VM and got it to the point where the next person can launch a real C4 pretraining run.

## What I verified

- The TPU VM exposes `4` JAX devices at runtime, so sharding should be sized to `jax.device_count()` rather than assuming 8 usable devices from the `v4-8` name.
- Hugging Face streaming for `allenai/c4` works on this machine.
- The repo can run the new Gemma 4-style preset locally.
- A short synthetic smoke run worked.
- A short streamed-C4 smoke run worked.
- The custom "4B" preset actually compiles to about `5.098B` parameters, so it is really closer to a 5B-class model.

## Files added or changed

- Custom model preset: `src/MaxText/configs/models/gemma4-4b.yml`
- Model registration: `src/MaxText/configs/types.py`
- Tokenizer mapping: `src/MaxText/utils/globals.py`
- Synthetic smoke launcher: `src/MaxText/configs/tpu/v4/gemma4_4b_smoke.sh`
- Streamed-C4 smoke launcher: `src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_smoke.sh`
- Real pretraining launcher: `src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh`

## Important repo detail

- `src/maxtext` is a symlink to `src/MaxText`. Git tracks the uppercase path, so diffs and status show `src/MaxText/...` even if commands used `src/maxtext/...`.

## Custom model config

The new preset is a dense text-only Gemma 4-style model with:

- `base_num_decoder_layers: 36`
- `base_emb_dim: 2688`
- `base_mlp_dim: 10752`
- `base_num_query_heads: 16`
- `base_num_kv_heads: 8`
- `num_experts: 1`

## Smoke tests that succeeded

- Synthetic smoke run compiled and trained successfully.
- Streamed-C4 smoke run completed successfully with HF streaming plus the Gemma tokenizer.
- The C4 smoke run produced training metrics and real token throughput, so the data path is live.

## Fixes made during bring-up

- Launchers now work with this machine's repo `.venv` and `PYTHONPATH`.
- Removed the duplicate `M_RUN_NAME` export issue from the earlier scripts.
- `gcs_metrics` defaults were adjusted so local-output dry runs do not fail on shutdown.
- The pretraining launcher auto-detects local output vs `gs://...` and only enables GCS-only behavior when appropriate.

## Pretraining launcher behavior

Conservative defaults for this host:

- `per_device_batch_size=1`
- `max_target_length=512`
- `remat_policy=full`
- `checkpoint_period=250`

If `OUTPUT_PATH` is `gs://...`, the launcher enables:

- `async_checkpointing=true`
- `gcs_metrics=true`
- `save_config_to_gcs=true`

If `OUTPUT_PATH` is local, those are disabled automatically.

## Dry-run result

- I ran a real local dry run with checkpointing enabled.
- Training, data loading, and config setup all worked.
- Orbax checkpoint writing also worked, but it started writing a very large checkpoint.
- The local dry run had to be stopped because a single full-state checkpoint for this model was already growing to about `41G` under `/tmp`.
- I cleaned that temporary dry-run directory afterward.

## Current blockers and uncertainties

- No long real pretraining run has been launched yet.
- We still need the actual GCS output path.
- Checkpointing is heavy for this model size, so checkpoint cadence matters.
- TensorBoard in the env still has the earlier `pkg_resources` issue if someone wants the local TensorBoard workflow fixed.
- HF access worked unauthenticated on this VM during tests, but using `HF_TOKEN` is still safer for long runs.

## Current repo status worth noting

- There are untracked or extra items not created as part of the final launcher flow:
  - `metrics_step_000000_to_step_000002.txt`
  - `../maxtext-upstream/`

## Next step

Run the real job from `maxtext-main` once a bucket path is chosen:

```bash
bash src/maxtext/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh \
  OUTPUT_PATH=gs://<your-bucket>/runs/gemma4-4b-pretrain
```

Optional validation during training:

```bash
bash src/maxtext/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh \
  OUTPUT_PATH=gs://<your-bucket>/runs/gemma4-4b-pretrain \
  EVAL_INTERVAL=100 \
  EVAL_STEPS=10
```

The safest first production launch is still a shorter bounded run on GCS before committing to a long pretraining job.
