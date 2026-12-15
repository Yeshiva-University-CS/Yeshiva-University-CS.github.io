# Gemma 4 4B Model — Full Pretraining Run

Date: 2026-04-29

## Overview

Today we launched a full 180K-step pretraining run for the Gemma 4 "4B" model
(actually 5.098B parameters) on C4 data streamed from HuggingFace. The run
targets approximately 24 hours on our v4-8 TPU. Checkpoints are saved to GCS
every 18K steps, with all 10 checkpoints kept.

This follows the successful 2B run (77K steps, completed 2026-04-28) and uses
the same infrastructure, tokenizer, and data pipeline.

## GCS bucket

- Bucket: `gs://ml-capstone-2026-maxtext-richj-20260412`
- Location: `US-CENTRAL2`, Standard class
- Total used at launch: ~1.16 TB
- Free space: ~14.84 TB
- The `gcloud` CLI on this VM is still broken (Python 3.8 incompatibility),
  but the Python `google-cloud-storage` library works fine, and that is what
  MaxText and our scripts use.

## Prior runs in the bucket

| Run | Size | Notes |
|-----|------|-------|
| Rich's gemma4-4b-c4-20260412 (1.05B model) | ~86 GB | 100K steps, completed Apr 12-13 |
| Our gemma4-2b (2.039B model) | ~84 GB | 77K steps, 4 checkpoints, completed Apr 28 |

## 4B model architecture (gemma4-4b.yml)

| Parameter                | Value        |
|--------------------------|--------------|
| base_num_decoder_layers  | 36           |
| base_emb_dim             | 2688         |
| base_num_query_heads     | 16           |
| base_num_kv_heads        | 8            |
| base_mlp_dim             | 10752        |
| head_dim                 | 256          |
| global_head_dim          | 512          |
| global_num_kv_heads      | 2            |
| vocab_size               | 262144       |
| decoder_block            | gemma4       |
| num_experts              | 1            |
| **Confirmed param count**| **5.098B**   |

This is the same model registered in the April 22 handoff. All Gemma 4 features
are present: sliding window attention, post-attn/ffw norms, shared KV
projections, RoPE, logit soft cap.

## Training run in progress

Launched at 2026-04-29 16:58 UTC via:

```bash
cd maxtext-main && \
nohup bash src/maxtext/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh \
  OUTPUT_PATH=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain \
  RUN_NAME=gemma4_4b_c4_hf_pretrain_2026-04-29-16-49 \
  > /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_4b.log 2>&1 &
```

### Run parameters

| Parameter                     | Value                                                |
|-------------------------------|------------------------------------------------------|
| model_name                    | gemma4-4b                                            |
| run_name                      | gemma4_4b_c4_hf_pretrain_2026-04-29-16-49            |
| base_output_directory         | gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain |
| dataset                       | allenai/c4 (en, streamed from HF)                    |
| tokenizer                     | google/gemma-4-26b-a4b-it (HuggingFace)              |
| steps                         | 180,000                                              |
| per_device_batch_size         | 1                                                    |
| max_target_length             | 512                                                  |
| remat_policy                  | full                                                 |
| checkpoint_period             | 18,000                                               |
| max_num_checkpoints_to_keep   | 10                                                   |
| async_checkpointing           | true                                                 |
| gcs_metrics                   | true                                                 |
| save_checkpoint_on_completion | true (default)                                       |
| ici_fsdp_parallelism          | -1 (auto)                                            |
| ici_tensor_parallelism        | 1                                                    |

### Observed performance (first ~270 steps)

| Metric              | Value                        |
|----------------------|------------------------------|
| Step time            | ~0.48 s/step (steady state)  |
| TFLOP/s/device       | ~33                          |
| Tokens/sec/device    | ~1,065                       |
| HBM per chip         | 23.9 / 30.75 GB (77.7%)     |
| Initial loss         | ~12.97 (expected for random init) |

### Estimated completion

At 0.48 s/step, 180K steps ≈ 24 hours. The run should finish around
**~17:00 UTC on April 30** (~1 PM ET).

### Checkpoint schedule

Each full-state checkpoint (params + Adam optimizer mu and nu) is ~57 GB.
With 10 kept, peak storage is ~570 GB — well within the ~14.84 TB free.

| Checkpoint Step | Estimated Time (UTC) |
|----------------|---------------------|
| 18,000         | ~19:20 Apr 29       |
| 36,000         | ~21:40 Apr 29       |
| 54,000         | ~00:00 Apr 30       |
| 72,000         | ~02:20 Apr 30       |
| 90,000         | ~04:40 Apr 30       |
| 108,000        | ~07:00 Apr 30       |
| 126,000        | ~09:20 Apr 30       |
| 144,000        | ~11:40 Apr 30       |
| 162,000        | ~14:00 Apr 30       |
| 179,999 (final)| ~16:20 Apr 30       |

### What each checkpoint contains

| Component                              | Size     |
|----------------------------------------|----------|
| Model params (5.098B × 4 bytes f32)    | ~19.1 GB |
| Adam optimizer `mu` (same shape)       | ~19.1 GB |
| Adam optimizer `nu` (same shape)       | ~19.1 GB |
| OCDBT/Orbax metadata + shard overhead  | ~2 GB    |
| **Per checkpoint total**               | **~57 GB** |

## Files changed

- **Launcher script updated:**
  `src/MaxText/configs/tpu/v4/gemma4_4b_c4_hf_pretrain.sh`
  - `STEPS` default: 1000 → 180,000
  - `CHECKPOINT_PERIOD` default: 250 → 18,000
  - `MAX_NUM_CHECKPOINTS_TO_KEEP` default: 4 → 10

No new model configs, registrations, or code changes were needed — the 4B model
was already registered from the April 22 session.

## TensorBoard

TensorBoard is running on port 6006:

```bash
/home/Zacha/capstone/AI-Capstone-2026/.venv/bin/python3 -m tensorboard.main \
  --logdir='gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain/' \
  --port=6006 --bind_all
```

### Important: do NOT use the system `tensorboard` command

The system-installed `tensorboard` (at `/home/Zacha/.local/bin/tensorboard`)
runs on Python 3.8 and **cannot read `gs://` paths**. It will silently show
"No data" even though data exists. You must use the venv's TensorBoard as shown
above.

### Known issue: ProfilePlugin crash

The `tensorboard_plugin_profile` package has a protobuf version
incompatibility. TensorBoard starts but the Profile tab is broken. Scalar
metrics (loss, learning rate, throughput, etc.) work fine.

### Port forwarding

TensorBoard's port is not auto-detected by VS Code Remote-SSH.
To access it in your browser:

1. Open the **Ports** panel in the bottom bar of VS Code
2. Click **Add Port** and enter `6006`
3. Open `http://localhost:6006` in your browser

## Monitoring the run

### Watch live logs

```bash
tail -f /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_4b.log
```

### Check if the process is still running

```bash
ps aux | grep gemma4-4b | grep -v grep
```

### Check checkpoints in GCS

```python
from google.cloud import storage
client = storage.Client()
bucket = client.bucket('ml-capstone-2026-maxtext-richj-20260412')
for p in client.list_blobs(bucket, prefix='runs/gemma4-4b-pretrain/', delimiter='/'):
    pass
for prefix in client.list_blobs(bucket, prefix='runs/gemma4-4b-pretrain/', delimiter='/').prefixes:
    print(prefix)
```

## System state

- TPU VM: `t1v-n-7dbd33d2-w-0` (v4-8, 4 chips, US-CENTRAL2)
- JAX 0.10.0, Python 3.12
- Disk: ~63 GB free on `/`
- RAM: ~393 GB free
- The run is detached via `nohup` and will survive SSH disconnects
- TensorBoard is also running (port 6006) but will stop if the terminal is
  closed — relaunch with the command above if needed

## Comparison: 2B vs 4B runs

| Metric               | 2B run (Apr 28)     | 4B run (Apr 29)      |
|----------------------|---------------------|----------------------|
| Actual params        | 2.039B              | 5.098B               |
| Steps                | 77,000              | 180,000              |
| Step time            | ~0.22 s             | ~0.48 s              |
| Wall clock           | ~5 hours            | ~24 hours (est.)     |
| HBM usage            | 6.08 GB (19.8%)     | 23.9 GB (77.7%)      |
| TFLOP/s/device       | ~29                 | ~33                  |
| Checkpoint size      | ~21 GB              | ~57 GB               |
| Checkpoints kept     | 4                   | 10                   |
| Peak storage         | ~84 GB              | ~570 GB              |

## Next steps

1. Wait for the 180K-step run to complete (~24 hours)
2. Evaluate the trained checkpoint (perplexity, sample generation)
3. Compare loss curves: 2B vs 4B vs Rich's 1B run
4. Optionally convert checkpoint for inference
