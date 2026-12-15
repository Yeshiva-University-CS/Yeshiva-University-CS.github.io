# AI-Driven Stock Execution & LLM Pretraining — Capstone Project

**Team Claude** · Charles Lando, Manny Nagel, Zachary Mankowitz  
Yeshiva University · Semester 8 Capstone · 2026

---

## Overview

This repository contains our capstone project exploring **AI-powered algorithmic stock execution** and **large language model pretraining from scratch**. The project follows a progressive arc across two tracks:

**Track 1 — Algorithmic Execution (Parts 1–4):** Teaching AI agents to buy stocks while minimizing price impact (slippage), progressing from LLM API calls → LLM-as-agent simulation → DNN behavior cloning → GRU-RNN behavior cloning and IPPO reinforcement learning.

**Track 2 — LLM Pretraining (Part Gemma):** Pretraining Google's Gemma 4 architecture from scratch on Cloud TPU v4-8 hardware, then supervised fine-tuning on a custom 100K instruction dataset.

### Key Results

| Milestone | Result |
|-----------|--------|
| LLM trading agent (Part 2) | +0.0 bps VWAP slippage on GOOG |
| DNN behavior cloning (Part 3) | 100% accuracy on TWAP, 73.6% on VWAP |
| RNN behavior cloning (Part 4) | Best F1 = 0.401 (cross-day VWAP) |
| IPPO reinforcement learning (Part 4) | **0.50 bps VWAP slippage** on AAPL |
| Gemma 4 pretraining (Part Gemma) | 2B and 5B models trained on C4 |
| SFT fine-tuning (Part Gemma) | Conversational formatting learned from 100K examples |

### 📄 Project Write-Ups

For a detailed explanation of everything that was done, see the two comprehensive write-ups in the repo root:

- **[capstone_writeup_parts_1234.md](capstone_writeup_parts_1234.md)** — Full write-up of the algorithmic execution track: LLM API experiments, Gemini-as-agent trading simulation, DNN and RNN behavior cloning, and IPPO reinforcement learning.
- **[capstone_writeup_part_gemma.md](capstone_writeup_part_gemma.md)** — Full write-up of the LLM pretraining track: TPU infrastructure, Gemma 4 architecture design, C4 pretraining, inference debugging, SFT fine-tuning, and model evaluation.

---

## Repository Structure

```
├── Part 1/                 # LLM API exploration + JAX/Flax MNIST intro
│   ├── Calling Gemini.py       # Gemini API connectivity test
│   ├── Loading lobster.py      # LOBSTER orderbook → Gemini analysis
│   └── jax_model.py            # CNN on MNIST (JAX/Flax/Optax)
│
├── Part 2/                 # LLM-as-trading-agent simulation
│   ├── model.py                # TWAP/VWAP execution sim with Gemini
│   └── Outputs.md              # Trade logs and slippage results
│
├── Part 3/                 # DNN behavior cloning (JAX/Flax)
│   ├── baseline_agent.py       # Rule-based TWAP/VWAP expert agent
│   ├── data-generator.py       # 2h/5min dataset builder
│   ├── data-generator2.py      # 6h/30s dataset builder (720 rows)
│   ├── run-dnn.py              # SimpleDNN training pipeline
│   └── plots/                  # Visualization outputs
│
├── Part 4/                 # Advanced BC + Reinforcement Learning
│   ├── data_pipeline_l5.py     # L5 orderbook → 33-feature sequences
│   ├── models.py               # GRU, 2-layer GRU, MLP (Flax NNX)
│   ├── train_rnn_bc.py         # RNN behavior cloning training loop
│   └── experiment_log.md       # 12+ experiment runs with results
│
├── Part Gemma/             # LLM pretraining & fine-tuning
│   ├── inference.py            # Custom JAX/Flax inference pipeline
│   ├── inference_sft.py        # SFT inference with chat templates
│   ├── build_sft_mixture.py    # 100K SFT dataset builder
│   ├── run_sft.sh              # SFT training launcher
│   ├── full_model_comparison.md  # 17-prompt evaluation (Base vs SFT)
│   └── HANDOFF_*.md            # 6 detailed session handoff documents
│
├── JaxMARL-HFT/            # GPU-accelerated multi-agent RL framework
│   ├── gymnax_exchange/        # LOBSTER-based trading environment
│   ├── config/                 # Environment and training configs
│   └── evaluate_vwap.py        # VWAP slippage evaluation script
│
├── Datasets/               # LOBSTER market data (GOOG, AAPL)
├── maxtext-main/           # MaxText distributed training framework
└── maxtext-upstream/       # Upstream MaxText reference
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **ML Framework** | JAX, Flax (Linen + NNX), Optax |
| **LLM APIs** | Google Gemini 2.5 Flash |
| **RL Framework** | JaxMARL-HFT (IPPO) |
| **LLM Training** | MaxText, Orbax, HuggingFace Datasets |
| **Hardware** | NVIDIA GPUs (CUDA), Google Cloud TPU v4-8 |
| **Data** | LOBSTER L1/L5 (GOOG, AAPL), C4 English corpus |
| **Storage** | Google Cloud Storage (GCS) |
| **Monitoring** | TensorBoard, WandB |

---

## Data

- **LOBSTER** (Limit Order Book System — The Efficient Reconstructor): Tick-by-tick NASDAQ order book reconstructions for GOOG (2012) and AAPL (2012–2021, 11 days)
- **C4** (Colossal Clean Crawled Corpus): Multi-terabyte English text dataset streamed from HuggingFace for LLM pretraining
- **SFT Mixture** (`TeamClaude/sft-100k-mixture`): 100K instruction-following examples from 3 public sources

---

## Getting Started

```bash
# Clone and set up the Python environment
uv sync

# Run Part 3 DNN training
uv run python "Part 3/run-dnn.py"

# Run Part 4 RNN behavior cloning
uv run python "Part 4/train_rnn_bc.py"
```

For JaxMARL-HFT RL training and Part Gemma LLM pretraining, see the respective directories' documentation and handoff notes.