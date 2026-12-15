# Part Gemma: Pretraining and Fine-Tuning a Large Language Model from Scratch

**Team:** Charles Lando, Manny Nagel, Zachary Mankowitz  
**Course:** Capstone — Semester 8, Yeshiva University

---

## Executive Summary

Part Gemma is an independent track of the capstone project in which the team **pretrained Google's Gemma 4 architecture from scratch** on Cloud TPU hardware, then **supervised fine-tuned (SFT)** the resulting model on a custom 100K-example instruction dataset. The goal was to gain hands-on experience with the full LLM lifecycle — from raw weight initialization to a conversational model — using production-grade infrastructure.

The team successfully:

1. Set up and debugged a **v4-8 TPU VM** (4 TPU chips, 400 GB RAM) running the **MaxText** distributed training framework
2. Designed two custom model architectures: a **2B-parameter** variant and a **5B-parameter** variant of Gemma 4
3. Pretrained both models on the **C4 (Colossal Clean Crawled Corpus)** English dataset streamed from HuggingFace
4. Built a custom **inference pipeline** and diagnosed a critical `<bos>` token bug
5. Curated a **100K-row SFT mixture dataset** from three public sources and fine-tuned the 5B model
6. Evaluated all four model variants (2B Base, 2B SFT, 4B Base, 4B SFT) across 17 prompts
7. Launched **extended pretraining** with 16× gradient accumulation to address hallucination issues

---

## 1. Infrastructure Setup

### The Hardware

All training ran on a **Google Cloud TPU v4-8 VM** (`t1v-n-7dbd33d2-w-0`) located in `US-CENTRAL2`:

| Resource | Specification |
|----------|---------------|
| TPU | v4-8 (4 chips) |
| RAM | 400 GB |
| CPU | 240-core AMD EPYC |
| Local Disk | ~70 GB usable |
| JAX Version | 0.10.0 |
| Python | 3.12 (via `uv` venv) |

Checkpoints and TensorBoard logs were written to a **Google Cloud Storage bucket** (`gs://ml-capstone-2026-maxtext-richj-20260412`, ~15.75 TB capacity).

### The Training Framework: MaxText

**MaxText** is Google's open-source, JAX-based distributed training framework for LLMs. It handles model parallelism (FSDP), checkpointing (via Orbax), data loading, and TensorBoard logging. The team:

- Installed MaxText with TPU-specific dependencies into a `uv`-managed virtual environment
- Fixed a corrupted local repository by fetching missing `models/` directory files from the official `AI-Hypercomputer/maxtext` upstream
- Resolved HuggingFace gated repository restrictions for Gemma model access
- Fixed TensorBoard's `pkg_resources` error by downgrading `setuptools`
- Debugged JAX gRPC port binding issues requiring `sudo` for TPU socket access

### Data Source: C4

The **C4 (Colossal Clean Crawled Corpus)** dataset — a multi-terabyte English text corpus derived from Common Crawl — was streamed directly from HuggingFace (`allenai/c4`) to avoid downloading the entire dataset to the limited local disk.

---

## 2. Model Architectures

The team designed two custom Gemma 4 model configurations as MaxText YAML presets, both using the full Gemma 4 decoder block with sliding window attention, post-attention/FFW norms, shared KV projections, RoPE positional encoding, and logit soft capping.

### Gemma 4 "2B" (2.039 Billion Parameters)

| Parameter | Value |
|-----------|-------|
| Decoder Layers | 28 |
| Embedding Dimension | 1,792 |
| MLP Dimension | 7,168 |
| Query Heads | 16 |
| KV Heads | 8 |
| Head Dimension | 192 |
| Global Head Dimension | 384 |
| Global KV Heads | 2 |
| Vocabulary Size | 262,144 |
| **Total Parameters** | **2.039B** |

Designed to fit comfortably within a 24-hour training window on the v4-8.

### Gemma 4 "4B" (5.098 Billion Parameters)

| Parameter | Value |
|-----------|-------|
| Decoder Layers | 36 |
| Embedding Dimension | 2,688 |
| MLP Dimension | 10,752 |
| Query Heads | 16 |
| KV Heads | 8 |
| Head Dimension | 256 |
| Global Head Dimension | 512 |
| Global KV Heads | 2 |
| Vocabulary Size | 262,144 |
| **Total Parameters** | **5.098B** |

Despite being labeled "4B," the actual parameter count is ~5.1B due to the large vocabulary embedding matrix (262,144 × 2,688).

> **Note:** A prior training run by a collaborator (Rich) used a different architecture with only 1.05B parameters, a 640-dim embedding, and a Qwen-derived 151K vocabulary — a completely different model despite using the same framework.

---

## 3. Pretraining Runs

### Run 1: Gemma 4 2B — 77K Steps (~5 hours)

| Parameter | Value |
|-----------|-------|
| Steps | 77,000 |
| Sequence Length | 512 tokens |
| Per-Device Batch Size | 1 |
| Global Batch Size | 4 |
| Step Time | ~0.22 s |
| HBM Usage | 6.08 / 30.75 GB (19.8%) |
| Throughput | ~2,300 tokens/sec/device |
| TFLOP/s/device | ~29 |
| Checkpoint Size | ~21 GB each |
| Checkpoints Kept | 4 (peak ~84 GB) |
| **Total Tokens Seen** | **~157 million** |
| **Total Wall Time** | **~5 hours** |

The loss dropped from ~13.0 (random initialization) to progressively lower values over 77K steps.

### Run 2: Gemma 4 "4B" (5.098B) — 180K Steps (~24 hours)

| Parameter | Value |
|-----------|-------|
| Steps | 180,000 |
| Sequence Length | 512 tokens |
| Per-Device Batch Size | 1 |
| Global Batch Size | 4 |
| Step Time | ~0.48 s |
| HBM Usage | 23.9 / 30.75 GB (77.7%) |
| Throughput | ~1,065 tokens/sec/device |
| TFLOP/s/device | ~33 |
| Checkpoint Size | ~57 GB each |
| Checkpoints Kept | 10 (peak ~570 GB) |
| **Total Tokens Seen** | **~368 million** |
| **Total Wall Time** | **~24 hours** |

Each 5.1B checkpoint contains the model parameters (~19.1 GB), Adam optimizer `mu` state (~19.1 GB), Adam optimizer `nu` state (~19.1 GB), and Orbax/OCDBT metadata (~2 GB), totaling ~57 GB.

### Comparison of Pretraining Runs

| Metric | 2B Run | 4B Run |
|--------|:------:|:------:|
| Actual Parameters | 2.039B | 5.098B |
| Steps | 77,000 | 180,000 |
| Step Time | ~0.22 s | ~0.48 s |
| Wall Clock | ~5 hours | ~24 hours |
| HBM Usage | 19.8% | 77.7% |
| Checkpoint Size | ~21 GB | ~57 GB |
| Total Tokens | ~157M | ~368M |

---

## 4. Inference Pipeline and the `<bos>` Token Bug

### Building the Inference Pipeline

After pretraining, the team built a custom inference script (`inference.py`) that bypasses MaxText's complex production `MaxEngine` in favor of a direct JAX/Flax `apply()` loop. This provided total control over:

- Dynamic model preset selection (2B or 4B)
- TPU device mesh configuration
- Proper padding and attention masking
- Tokenizer handling

### Initial Results: Broken Output

The first inference tests produced alarming results. Both models either:
- Emitted an **End-of-Sequence (EOS) token immediately** (producing no output), or
- Fell into **repetitive sub-word token loops** (e.g., `DeletionDeletionDeletion...` or `000000...`)

Example initial outputs:

| Prompt | 2B Output | 4B Output |
|--------|-----------|-----------|
| "The meaning of life is" | `[EOS at step 1]` | `[EOS at step 1]` |
| "A funny joke about YU computer science is" | `DeletionDeletionDeletion...` (64 tokens) | `[EOS at step 1]` |
| "1+1=" | `énonénonénon...` (64 tokens) | `[64 blank spaces]` |

### Root Cause: Missing `<bos>` Token

After extensive debugging — including testing different tokenizers and decoding strategies — the team discovered the true root cause: a **missing Start-of-Sequence (`<bos>`) token**.

Gemma models are extremely sensitive to the `<bos>` token (Token ID `2`). The HuggingFace tokenizer for `google/gemma-4-26b-a4b-it` does *not* automatically prepend `<bos>` when `add_special_tokens=True` is passed to `.encode()`. Without it, the model fails to recognize the start of a valid sequence.

**The fix**: manually prepend `tokenizer.bos_token_id` to every input sequence.

### Fixed Base Model Results

After the `<bos>` fix, both models generated coherent (though factually incorrect) text continuations:

| Prompt | 2B (Fixed) | 4B (Fixed) |
|--------|------------|------------|
| "The capital of France is" | "a city of only a few places in the Philippines..." | "the world's second-highest-ever capital..." |
| "Artificial intelligence will" | "tell you about the various ways to deal with your medical needs..." | "grow up to 60% by the year 2050..." |
| "In the year 2050" | "a lot is known about the fact that a lot of people are still on the horizon..." | "a number of companies were looking for ways to improve their operations..." |

The 4B model demonstrated slightly more sophisticated grammar and coherence, but both models **hallucinated heavily** — they are raw base models trained on only ~157M–368M tokens. For reference, production LLMs are typically trained on 1–15 trillion tokens. The models had learned English grammar and sentence structure, but lacked the depth of world knowledge to produce factually grounded text.

---

## 5. Supervised Fine-Tuning (SFT)

### The Problem: Base Models Can't Follow Instructions

Base models are trained to predict the next token in a text sequence. They do not understand the concept of "questions" and "answers" — they simply continue text. To make the models conversational, **Supervised Fine-Tuning (SFT)** was performed, which teaches the model the structure of instruction-following dialogue.

### Building the 100K SFT Mixture Dataset

The team curated a custom training dataset from three public sources, balancing reasoning, conversational fluency, and real-world prompt diversity:

| Source | Rows | Share | Purpose |
|--------|:----:|:-----:|---------|
| `PrimeIntellect/SYNTHETIC-2-SFT-verified` | 60,000 | 60% | Logic Core — reasoning, math, coding |
| `Magpie-Align/Magpie-Llama-3.1-Pro-300K-Filtered` | 30,000 | 30% | Conversational Glue — multi-turn fluidity |
| `allenai/WildChat-4.8M` (non-toxic, English only) | 10,000 | 10% | Human Element — real-world prompts with typos, ambiguity |

All rows were normalized to OpenAI messages format (`[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]`), shuffled, and exported as a Parquet file. The dataset was uploaded to HuggingFace as `TeamClaude/sft-100k-mixture` for streaming access during training.

### Chat Template Fix

A critical compatibility issue was discovered: the Gemma 4 IT tokenizer's default chat template inserts `<|channel>thought` markers when `add_generation_prompt=True`, which breaks MaxText's SFT loss masking verification. The team created a simplified chat template using the `<|turn>role\ncontent<turn|>\n` format that passes all validation checks.

### SFT Training Configuration

| Parameter | Value |
|-----------|-------|
| Base Checkpoint | Step 179,999 (4B pretrain) |
| Steps | 10,000 |
| Learning Rate | 2e-5 |
| Sequence Length | 2,048 tokens |
| Per-Device Batch Size | 1 |
| Packing | Enabled |
| SFT Masking | Completion-only (loss only on assistant responses) |
| Checkpoint Period | Every 1,000 steps |
| Max Checkpoints Kept | 3 (~171 GB peak) |
| HBM Usage | 25.3 / 30.75 GB (82%) |
| **Step Time** | **~0.938 s** |
| **Total Wall Time** | **~2.5 hours** |

### SFT Results: Structure Without Substance

After SFT, both models learned the **format** of conversational responses — they produced structured answers with headers, bullet points, and numbered lists. However, the content remained largely hallucinated and often fell into repetitive patterns.

Selected examples from the 17-prompt evaluation:

| Prompt | 4B Base | 4B SFT |
|--------|---------|--------|
| "The capital of France is" | "the world's second-highest-ever capital of the country..." | "The capital of France is indeed the capital of France. It is located in France, at the foot of the D-Day line..." (repeats) |
| "What is 1+1?" | "And how do I convert 400 photos to 1000?" | "1+1 is a common theme in the Bible, and it's often used in the context of the Bible to describe the nature of God..." |
| "Tell me a funny joke" | "about a lot of people I have met in a bar..." | "Yes, I've got a funny joke! ...I'm just a computer program, so I don't have anything else to say." |
| "Artificial intelligence will" | "grow up to 60% by the year 2050..." | "The world of computer science is evolving rapidly. This is a growing concern for several reasons: 1. **Increased complexity**..." |

**Key observations:**
- SFT successfully taught the models **chat structure** — responses use markdown formatting, numbered lists, and section headers
- Content remains **factually wrong** — the models hallucinate confidently (e.g., claiming France's capital is "at the foot of the D-Day line")
- **Repetitive loops** persist — phrases like "the concept of a more nuanced approach" repeat within single responses
- The 4B model shows more sophisticated sentence structure than the 2B model in both base and SFT variants
- Neither model can perform basic arithmetic (1+1 = ?)

---

## 6. Extended Pretraining: Fixing Hallucinations

### Root Cause Analysis

The team traced the hallucination and repetition issues to **insufficient pretraining data**. The 4B model had only seen ~368 million tokens across 180K steps with a global batch size of 4. For comparison:

| Model | Tokens Seen | Typical LLM Range |
|-------|:-----------:|:------------------:|
| Our 4B (180K steps) | ~368M | — |
| Typical 7B LLM | — | 1–2 **trillion** |
| Llama 3 8B | — | 15 **trillion** |

The model had learned grammar and structure but hadn't seen enough data to build a reliable internal knowledge base.

### Solution: Gradient Accumulation

To feed the model significantly more data within a practical time window, the team enabled **gradient accumulation** with a factor of 16:

| Parameter | Original | Extended |
|-----------|:--------:|:--------:|
| Gradient Accumulation | 1 | 16 |
| Effective Global Batch | 4 | **64** |
| Tokens Per Step | 2,048 | **32,768** |
| Step Time | ~0.48 s | ~7.5 s |
| New Steps | — | 60,000 |
| **New Tokens** | — | **~1.96 billion** |
| **Estimated Wall Time** | — | **~5.2 days** |

The extended run resumed from checkpoint 180,000 and targeted step 240,000. Beyond increasing data volume, the larger effective batch size (64 vs. 4) produces smoother, more stable gradient estimates — critical for stable LLM training.

---

## 7. Files and Artifacts Produced

| File / Artifact | Description |
|-----------------|-------------|
| `gemma4-2b.yml` | Custom 2B model architecture config for MaxText |
| `gemma4-4b.yml` | Custom 5B model architecture config for MaxText |
| `inference.py` | Custom JAX/Flax inference pipeline for base models |
| `inference_sft.py` | Inference pipeline with chat template support for SFT models |
| `build_sft_mixture.py` | Script to build the 100K SFT dataset from 3 HuggingFace sources |
| `run_sft.sh` | Launcher script for SFT training |
| `base_model_comparison.md` | Inference outputs comparing 2B and 4B base models |
| `full_model_comparison.md` | Complete 17-prompt comparison: 2B Base, 2B SFT, 4B Base, 4B SFT |
| `TeamClaude/sft-100k-mixture` | HuggingFace dataset (public) with 100K SFT examples |
| GCS checkpoints | Pretrain and SFT checkpoints stored in Google Cloud Storage |
| 6 handoff documents | Detailed daily progress reports preserving context across sessions |

---

## 8. Lessons Learned

1. **The `<bos>` token is critical for Gemma models.** A single missing special token caused complete inference failure. Always verify the tokenizer's `add_special_tokens` behavior empirically — don't trust documentation alone.

2. **Pretraining data volume matters far more than model size.** A 5B-parameter model trained on only 368M tokens hallucinates aggressively. The bottleneck is data throughput, not architecture.

3. **SFT teaches format, not knowledge.** After fine-tuning, the model learned to structure responses with headers and bullet points, but the factual content remained as unreliable as the base model. SFT is a formatting layer, not a knowledge layer.

4. **Handoff documents are essential for multi-session work.** The team adopted a practice of generating detailed handoff sheets at the end of each work session, documenting findings, file changes, and next steps. This allowed seamless context transfer between sessions and team members.

5. **AI tooling evolved throughout the project.** The team progressed from Gemini 3.1 and Claude Opus 4.6 to GPT 5.4, finding that different models excelled at different tasks. AI was used not just for code generation but as a workflow tool — summarizing professor guidance from video, preserving context, and identifying risks before they became blockers.

6. **TPU debugging requires patience.** From JAX gRPC port binding issues to `nohup` syntax incompatibilities to TensorBoard protobuf crashes, the team resolved dozens of infrastructure issues that are invisible in cloud-managed training but critical for bare-metal TPU work.
