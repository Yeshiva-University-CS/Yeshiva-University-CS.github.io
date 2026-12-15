# Gemma 4 2B Model — Scale-down and Training Launch

Date: 2026-04-28

## Overview

Today we validated access to the GCS bucket, analyzed Rich's existing 100K-step
training run, scaled the Gemma 4 model down from 5B to 2B parameters to fit a
24-hour training window, smoke-tested the new config, fixed TensorBoard, and
launched a full pretraining run on C4 with checkpoints going to GCS.

## GCS bucket

- Bucket: `gs://ml-capstone-2026-maxtext-richj-20260412`
- Location: `US-CENTRAL2`, Standard class
- Total size: ~15.75 TB
- Read and write access confirmed from this VM
- The `gcloud` CLI on this VM is broken (Python 3.8 incompatibility with the
  installed snap), but the Python `google-cloud-storage` library works fine, and
  that is what MaxText uses.

## Rich's existing run

An existing run was found at `runs/gemma4-4b-c4-20260412/`:

- 100 checkpoints from step 0 through step 99,999 (every 1,000 steps)
- ~4.35 TB total
- TensorBoard logs present (88 MB events file)
- Ran on April 12–13, 2026, completed in ~16.3 hours

Why so much storage? Rich kept **all 100 checkpoints** (no
`max_num_checkpoints_to_keep` set). Each checkpoint is ~43 GB because it
stores more than just the 1B model weights:

| Component                              | Size    |
|----------------------------------------|---------|
| Model params (1.05B × 4 bytes f32)     | ~4.2 GB |
| Adam optimizer `mu` (same shape)       | ~4.2 GB |
| Adam optimizer `nu` (same shape)       | ~4.2 GB |
| OCDBT/Orbax metadata + shard overhead  | ~30 GB  |
| **Per checkpoint total**               | **~43 GB** |

100 checkpoints × 43 GB ≈ 4.3 TB. Our 2B run avoids this by keeping only the
last 4 checkpoints (`max_num_checkpoints_to_keep=4`), peaking at ~92 GB.

### Rich's model vs the original gemma4-4b.yml

Rich's model is **not** the same as our `gemma4-4b.yml`. Key differences:

| Parameter         | Rich's checkpoint | Our gemma4-4b.yml |
|-------------------|-------------------|--------------------|
| emb_dim           | 640               | 2688               |
| mlp_dim           | 10240             | 10752              |
| layers            | 34                | 36                 |
| vocab_size        | 151,643 (Qwen?)   | 262,144 (Gemma)    |
| head_dim          | 256               | 256                |
| **Total params**  | **~1.05B**        | **~5.0B**          |
| Checkpoint size   | ~43 GB            | ~56 GB (estimated) |

Rich's loss curve was extracted from TensorBoard — it shows a clean descent
from ~13 to much lower values over 100K steps.

## Decision: scale to 2B

The 5B model would take ~77 hours for 100K steps on our v4-8 — far too long.
We scaled down to ~2B to fit a 24-hour training window.

### 2B model architecture (gemma4-2b.yml)

| Parameter                | Value        |
|--------------------------|--------------|
| base_num_decoder_layers  | 28           |
| base_emb_dim             | 1792         |
| base_num_query_heads     | 16           |
| base_num_kv_heads        | 8            |
| base_mlp_dim             | 7168         |
| head_dim                 | 192          |
| global_head_dim          | 384          |
| global_num_kv_heads      | 2            |
| vocab_size               | 262144       |
| decoder_block            | gemma4       |
| num_experts              | 1            |
| **Confirmed param count**| **2.039B**   |

Everything else (sliding window, post-attn/ffw norms, shared KV projections,
RoPE settings, logit soft cap) is identical to gemma4-4b.yml.

## Smoke test results (synthetic data, 2 steps)

- Compilation and 2 training steps completed successfully
- Steady-state step time: ~0.22 seconds
- HBM per chip: 6.08 / 30.75 GB (19.8%) — plenty of headroom
- Tokens/sec/device: ~2,300
- Total TFLOP/s/device: ~29

## Files created or changed

- **New model config:** `src/MaxText/configs/models/gemma4-2b.yml`
- **Model registration:** added `"gemma4-2b"` to `ModelName` in
  `src/MaxText/configs/types.py`
- **Tokenizer mapping:** added `"gemma4-2b"` entry in
  `src/MaxText/utils/globals.py` (maps to `google/gemma-4-26b-a4b-it`)
- **Launcher script:** `src/MaxText/configs/tpu/v4/gemma4_2b_c4_hf_pretrain.sh`

## TensorBoard — working with caveats

The venv's TensorBoard had two issues that were resolved or worked around:

1. **`pkg_resources` missing** — `setuptools>=82` removed it. Fixed by
   downgrading: `uv pip install --python .venv/bin/python3 'setuptools<81'`
2. **ProfilePlugin protobuf crash** — the `tensorboard_plugin_profile` package
   has a protobuf version incompatibility (`Descriptors cannot be created
   directly`). TensorBoard starts but the Profile tab is broken. Scalar metrics
   (loss, learning rate, throughput, etc.) work fine.

### Important: do NOT use the system `tensorboard` command

The system-installed `tensorboard` (at `/home/Zacha/.local/bin/tensorboard`)
runs on Python 3.8 and **cannot read `gs://` paths**. It will silently show
"No data" even though data exists. You must use the venv's TensorBoard:

```bash
/home/Zacha/capstone/AI-Capstone-2026/.venv/bin/python3 -m tensorboard.main \
  --logdir='gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain/gemma4_2b_c4_hf_pretrain_2026-04-28-17-09/tensorboard/' \
  --port=6006 --bind_all
```

### Port forwarding

TensorBoard's port is not auto-detected by Antigravity / VS Code Remote-SSH.
To access it in your browser:

1. Open the **Ports** panel in the bottom bar of VS Code / Antigravity
2. Click **Add Port** and enter `6006`
3. Open `http://localhost:6006` in your browser

### Matplotlib fallback

If TensorBoard still doesn't work, metrics can be extracted by downloading the
events file via `google-cloud-storage` and plotting with matplotlib. This was
used to visualize Rich's 100K-step run.

## Training run in progress

Launched at 2026-04-28 17:09 UTC via:

```bash
cd maxtext-main && \
nohup bash src/maxtext/configs/tpu/v4/gemma4_2b_c4_hf_pretrain.sh \
  OUTPUT_PATH=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain \
  > /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_2b.log 2>&1 &
```

### Run parameters

| Parameter                     | Value                                                |
|-------------------------------|------------------------------------------------------|
| model_name                    | gemma4-2b                                            |
| run_name                      | gemma4_2b_c4_hf_pretrain_2026-04-28-17-09            |
| base_output_directory         | gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain |
| dataset                       | allenai/c4 (en, streamed from HF)                    |
| tokenizer                     | google/gemma-4-26b-a4b-it (HuggingFace)              |
| steps                         | 77,000                                               |
| per_device_batch_size         | 1                                                    |
| max_target_length             | 512                                                  |
| remat_policy                  | full                                                 |
| checkpoint_period             | 1,000                                                |
| max_num_checkpoints_to_keep   | 4                                                    |
| async_checkpointing           | true                                                 |
| gcs_metrics                   | true                                                 |
| ici_fsdp_parallelism          | -1 (auto)                                            |
| ici_tensor_parallelism        | 1                                                    |

### Observed throughput (first ~130 steps)

- ~0.22–0.23 seconds per step
- ~2,200–2,900 tokens/sec/device
- Loss starting at ~12.95–13.01 (expected for random init)
- Metrics files uploading to GCS successfully

### Estimated completion

At ~0.23s/step, 77K steps ≈ 4.9 hours. The run should finish around
**22:00 UTC on April 28** (about 5 PM ET).

### Checkpoint storage

Each checkpoint is ~23 GB. With max 4 kept, peak storage is ~92 GB — well
within the ~11.5 TB of free bucket space.

## Monitoring the run

### Watch live logs

```bash
tail -f /home/Zacha/capstone/AI-Capstone-2026/training_gemma4_2b.log
```

### Check if the process is still running

```bash
ps aux | grep gemma4-2b | grep -v grep
```

### View TensorBoard (from the VM)

```bash
/home/Zacha/capstone/AI-Capstone-2026/.venv/bin/python3 -m tensorboard.main \
  --logdir=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-2b-pretrain/ \
  --port=6006 --bind_all
```

### Check checkpoints in GCS

```python
from google.cloud import storage
client = storage.Client()
bucket = client.bucket('ml-capstone-2026-maxtext-richj-20260412')
for p in client.list_blobs(bucket, prefix='runs/gemma4-2b-pretrain/', delimiter='/'):
    pass
```

## System state

- TPU VM: `t1v-n-7dbd33d2-w-0` (v4-8, 4 chips, US-CENTRAL2)
- JAX 0.10.0, Python 3.12
- Disk: 63 GB free on `/`
- RAM: 393 GB free
- The run is detached via `nohup` and will survive SSH disconnects

## Next steps

1. Wait for the 77K-step run to complete (~5 hours)
2. Consider extending to more steps if time allows — the model can do ~395K
   steps in 24 hours at current throughput
3. Evaluate the trained checkpoint (perplexity, sample generation)
4. Optionally compare loss curves with Rich's 1B run
