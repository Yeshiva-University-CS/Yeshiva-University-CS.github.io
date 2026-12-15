# AI-Driven Stock Execution — Capstone Project Write-Up (Parts 1–4)

**Team:** Charles Lando, Manny Nagel, Zachary Mankowitz  
**Course:** Capstone — Semester 8, Yeshiva University

---

## Executive Summary

This capstone project explores progressively sophisticated approaches to **algorithmic stock execution** — the problem of buying or selling a large block of shares while minimizing price impact (slippage). The project follows a deliberate arc from simple experiments to production-grade AI:

| Part | Approach | Key Idea |
|------|----------|----------|
| **1** | LLM API calls + JAX intro | Can a general-purpose LLM analyze order book data? Can we train a basic model in JAX? |
| **2** | LLM-as-agent simulation | Use Gemini as a live trading agent on real LOBSTER market data |
| **3** | DNN behavior cloning | Replace the LLM with a fast, trained neural network that imitates a rule-based expert |
| **4** | RNN behavior cloning + Reinforcement Learning | Scale up with recurrent models, multi-day data, and IPPO-based RL |

The central theme is **VWAP execution** — buying shares such that the average purchase price tracks the Volume-Weighted Average Price, a standard industry benchmark. By the end of Part 4, the project achieves **0.50 basis points of VWAP slippage** using reinforcement learning — a result that would be considered excellent in institutional trading.

---

## Part 1: Exploration and Foundations

### Objective

Part 1 had two goals: (1) establish connectivity to a large language model (Google Gemini) and (2) gain hands-on experience with the JAX ecosystem (JAX, Flax, Optax) that would be used throughout the project.

### 1A — Gemini API and LOBSTER Data

The team first built a simple script to call the **Gemini 2.5 Flash** API using Google's `generativeai` Python SDK. This script served as a "hello world" to verify API access and understand the response format.

A more substantive experiment followed: loading real financial data from the **LOBSTER** dataset (Limit Order Book System — The Efficient Reconstructor). LOBSTER provides tick-by-tick reconstructions of the NASDAQ limit order book. The team used a sample day of **GOOG (Google) data from June 21, 2012**, which includes:

- **Orderbook file**: snapshots of the best bid/ask prices and sizes at each event
- **Message file**: a log of every order submission, cancellation, and execution

The script loads the Level-1 orderbook (best bid and best ask), formats the first 10 rows into a readable table, and sends them to Gemini with the prompt:

> *"Based on this limited snapshot, does it look like there is more selling pressure or buying pressure? Is it a good time to buy immediately?"*

Gemini analyzed the data and correctly identified **selling pressure** — the bid size was shrinking and the ask price dropped — concluding that it was *not* a good time to buy. While this was just a proof-of-concept (10 rows is far too little data for a real decision), it demonstrated that an LLM can interpret structured financial data and produce reasonable qualitative analysis.

### 1B — JAX/Flax Model Training (MNIST)

To build familiarity with the JAX machine learning stack, the team implemented a complete **CNN image classifier** on the MNIST handwritten digit dataset. This script exercises the same tools used in later parts:

- **Flax (`linen`)**: a neural network library for JAX, used to define the CNN architecture (two convolutional layers, pooling, dropout, and dense layers)
- **Optax**: JAX's optimizer library (Adam optimizer)
- **JIT compilation**: `@jax.jit` decorators to compile the training step for GPU/TPU acceleration
- **Functional training loop**: explicit train/eval steps with random number key (RNG) management — a JAX idiom where randomness is explicit and reproducible

The model achieved strong accuracy on MNIST (>99%), but the real value was in establishing the team's fluency with JAX's functional programming model, which differs significantly from frameworks like PyTorch.

### Key Takeaway

Part 1 validated two building blocks: access to LLM intelligence (Gemini) and the ability to train custom neural networks efficiently (JAX/Flax). Both would be critical in subsequent parts.

---

## Part 2: LLM-as-Agent — Simulated TWAP and VWAP Execution

### Objective

Part 2 asked: **can a general-purpose LLM act as a trading agent?** Instead of just analyzing data, the LLM now makes sequential buy/hold decisions in a simulated market replay.

### The Trading Problem

The simulation replays real LOBSTER market data and gives the agent a task: **buy 500 shares of GOOG** by executing in fixed lots of 100 shares. At each decision point, the agent sees the current market price, how many shares remain, and how much time is left. It must decide whether to **BUY 100 shares now** or **HOLD** (wait for the next opportunity).

Two execution benchmarks define "good performance":

- **TWAP (Time-Weighted Average Price)**: the average mid-price over the execution horizon, weighted by time. A TWAP strategy spaces trades evenly across time.
- **VWAP (Volume-Weighted Average Price)**: the average trade price weighted by volume. A VWAP strategy concentrates trades during periods of high market activity.

**Slippage** — the difference between the agent's average execution price and the benchmark — is the key metric. Lower is better; it is measured in **basis points (bps)**, where 1 bps = 0.01%.

### How the LLM Agent Works

At each of 10 evenly-spaced decision points across the 10,000-row data horizon, the system constructs a natural-language prompt and sends it to Gemini. The prompt includes:

- Current time and market price
- Total shares and remaining shares
- Time remaining
- Last trade details (for pacing)
- Strategy-specific context (for VWAP: market volume fraction and schedule deficit)
- Clear instructions to respond with only an integer

The LLM's text response is parsed with a regex to extract the trade quantity. Invalid responses default to HOLD.

### Results

| Metric | TWAP Strategy | VWAP Strategy |
|--------|:---:|:---:|
| **Shares Executed** | 500 / 500 ✅ | 500 / 500 ✅ |
| **Avg Execution Price** | $576.8040 | $576.3200 |
| **Benchmark** | $576.1359 | $576.3193 |
| **Slippage** | +$0.6681 (+11.6 bps) | +$0.0007 (+0.0 bps) |
| **Trades** | 5 of 10 steps | 5 of 10 steps |

The **VWAP run achieved near-zero slippage** (+0.0 bps), demonstrating that a well-prompted LLM can make surprisingly effective trade-timing decisions when given the right context. The TWAP run was less precise (+11.6 bps), likely because the first trade executed at the day's opening price spike ($580.23) before the market settled.

### Limitations Identified

Despite the strong single-run result, the approach has fundamental problems for real use:

1. **Latency**: each LLM API call takes ~1–2 seconds — far too slow for high-frequency trading
2. **Cost**: API calls at trading frequency would be expensive at scale
3. **Non-determinism**: the same prompt can yield different responses across runs
4. **No learning**: the LLM doesn't improve from experience; each call is independent

These limitations motivated the shift to trained neural network agents in Parts 3 and 4.

### AI Usage Reflection

The team noted that AI was effective for code generation but struggled with dependency management. JAX's rapid development cycle meant LLM training data was often outdated, leading to hours of trial-and-error resolving version conflicts — a recurring challenge when using AI for bleeding-edge library configuration.

---

## Part 3: DNN Behavior Cloning — Learning from an Expert

### Objective

Part 3 replaces the slow LLM agent with a **fast, trained neural network** that can make the same decisions in microseconds instead of seconds. The approach is **behavior cloning**: a supervised learning technique where the model learns to imitate an expert's actions.

### The Expert: Baseline Agent

The "expert" is a deterministic, rule-based **BaselineAgent** that implements two strategies:

- **Time-paced (TWAP)**: divides the total order into equal batches and spaces them evenly across the horizon. At each step, it checks whether it is "behind schedule" based on elapsed time fraction, and executes a batch if needed.
- **Volume-paced (VWAP)**: same logic, but pacing is based on cumulative market volume fraction rather than time. When market volume surges, the agent trades more aggressively; during quiet periods, it holds.

The baseline agent is not novel — it is a simple, well-understood algorithm. The goal of behavior cloning is to train a neural network that replicates this agent's decisions *from features alone*, without hard-coded rules, so it can later be extended to learn more complex strategies.

### Data Generation Pipeline

Two data generators were built to convert LOBSTER market data into labeled training datasets:

**Generator 1** (`data-generator.py`) — targets a 2-hour horizon with 5-minute decision intervals (24 decision steps). Used for initial development but yielded only ~24 rows per strategy — too few for meaningful DNN training.

**Generator 2** (`data-generator2.py`) — scales up to a **6-hour horizon** (the full trading day) with **30-second decision intervals**, producing **720 rows per strategy**. The order target is 14,400 shares in batches of 100 — a scenario requiring 144 BUY actions and 576 HOLD actions, creating an ~80/20 class imbalance.

Each row in the generated CSV contains:

| Feature | Description |
|---------|-------------|
| `time_frac` | Progress through the execution horizon (0→1) |
| `time_remaining_pct` | Inverse of time_frac (1→0) |
| `remaining_qty` / `remaining_frac` | How many shares still need to be executed |
| `market_volume` / `volume_frac` | Cumulative traded volume and its fraction of total |
| `bid` / `ask` / `mid` | Best bid, best ask, and midprice |
| `spread` | Bid-ask spread |
| `imbalance` | Order book imbalance: (bid_size − ask_size) / (bid_size + ask_size) |
| `mid_ret` | Log return of midprice vs. previous step |
| `label` | **0 = HOLD, 1 = BUY** (the expert's decision) |

The TWAP model receives only time and inventory features (4 features), since TWAP is purely time-paced. The VWAP model receives all 12 features, since it must learn volume-dependent patterns.

### The DNN Model

The model is a **3-layer MLP** (SimpleDNN) built in JAX/Flax:

```
Input → Dense(64) → LayerNorm → ReLU → Dropout(0.1)
      → Dense(64) → LayerNorm → ReLU → Dropout(0.1)
      → Dense(64) → LayerNorm → ReLU → Dropout(0.1)
      → Dense(2) → Logits (HOLD vs. BUY)
```

Key design decisions:
- **Weighted cross-entropy loss**: addresses the 80/20 class imbalance by up-weighting BUY errors. A scaling factor (`BUY_WEIGHT_SCALE = 0.5`) interpolates between uniform weights and full inverse-frequency weights.
- **Chronological train/test split**: the last 20% of rows are held out as a test set (preserving temporal order — no future leakage).
- **Z-score normalization**: features are standardized using training-set statistics.

### Results

| Strategy | Train Rows | Test Rows | Test Accuracy | Notes |
|----------|:---:|:---:|:---:|-------|
| **TWAP** | 576 | 144 | **1.000** (100%) | Perfect — TWAP is deterministic and trivially learnable from time features |
| **VWAP** | 576 | 144 | **0.736** (73.6%) | Harder — VWAP depends on stochastic volume patterns; some BUY signals missed |

The TWAP result validates the pipeline end-to-end: when the task is simple (time-paced execution), even a small MLP can learn it perfectly. The VWAP result shows that volume-sensitive execution is genuinely harder — the model achieves reasonable accuracy but misses some BUY signals where volume patterns are unusual.

### Key Takeaway

Behavior cloning on a single day works well for deterministic strategies but struggles with stochastic ones. This motivated Part 4's shift to multi-day training, richer features, and recurrent architectures.

---

## Part 4: Advanced Behavior Cloning + Reinforcement Learning

### Objective

Part 4 represents the capstone's most ambitious work, pursuing two parallel tracks:

1. **Behavior Cloning at Scale**: train GRU-based recurrent neural networks on 11 days of AAPL LOBSTER L5 data, testing whether temporal memory helps cross-day generalization
2. **Reinforcement Learning**: use the JaxMARL-HFT framework to train an IPPO (Independent PPO) agent that learns execution strategies from reward signals, not expert labels

### Track A: Scaled-Up Behavior Cloning

#### Data Pipeline (L5 Order Book)

The data pipeline (`data_pipeline_l5.py`) represents a major upgrade from Part 3. It processes **Level-5** LOBSTER order book data (5 levels of bid/ask prices and sizes, vs. Level-1 in Part 3) across **11 AAPL trading days** spanning 2012–2021.

Each timestep is represented by **33 features**:

- **20 raw L5 book features**: The 5 best bid prices, 5 best bid sizes, 5 best ask prices, and 5 best ask sizes — a much deeper view of market supply and demand
- **9 engineered market microstructure features**:
  - `mid` — midprice (average of best bid and ask)
  - `microprice` — size-weighted midprice, biased toward the thinner side of the book
  - `spread` — bid-ask spread (tighter = more liquid)
  - `l1_imbalance` — order imbalance at Level 1
  - `deep_imbalance` — order imbalance aggregated across all 5 levels
  - `total_bid_depth` / `total_ask_depth` — total shares across all bid/ask levels
  - `mid_return` — log return of midprice (momentum signal)
  - `volume_frac` — cumulative volume fraction for VWAP tracking
- **4 execution state features**: time fraction, time remaining, remaining quantity (normalized two ways)

The data is organized into **overlapping sequences of length 64** for RNN training, and split by day: 9 days for training (5,913 sequences) and 2 days for testing (1,314 sequences). Z-score normalization is computed on training data only.

#### Model Architectures (Flax NNX)

Three architectures were implemented:

**1. ActorRNN (Single-Layer GRU)**
```
obs(33) → Dense(128) → LayerNorm → ReLU → Dropout
        → GRU(128) [temporal processing]
        → Dense(128) → LayerNorm → ReLU → Dropout
        → Dense(2) → BUY/HOLD logits
```
~120K parameters. The GRU (Gated Recurrent Unit) maintains a hidden state across timesteps, allowing the model to remember recent price movements and volume patterns.

**2. ActorRNN2Layer (Two-Layer GRU)**
Same structure but stacks two GRU layers with intermediate normalization. ~219K parameters. The hypothesis: deeper recurrence captures more complex temporal dependencies.

**3. MLPActor (No Recurrence)**
A 3-layer MLP baseline (~38K parameters) that processes each timestep independently. Included to test whether temporal memory actually helps.

All models use the modern **Flax NNX** API (a PyTorch-like mutable interface, replacing the older `linen` functional API).

#### Hyperparameter Sweep (10 Experiments)

The team ran a systematic sweep varying architecture, hidden dimension, sequence length, learning rate, and BUY class weight:

| Run | Configuration | Params | Test Accuracy | Best F1 | Best Epoch |
|-----|--------------|:---:|:---:|:---:|:---:|
| 1 | GRU h=64 | 31K | 0.746 | 0.266 | 10 |
| 2 | GRU h=128 | 120K | 0.769 | 0.319 | 1 |
| 3 | 2-Layer GRU h=128 | 219K | 0.755 | 0.307 | 1 |
| 4 | GRU h=128 seq=32 | 120K | 0.759 | 0.308 | 1 |
| 5 | GRU h=128 seq=128 | 120K | 0.761 | 0.275 | 1 |
| 6 | GRU h=128 lr=1e-3 | 120K | 0.747 | 0.330 | 1 |
| 7 | GRU h=128 lr=1e-4 | 120K | 0.755 | 0.306 | 10 |
| 8 | GRU h=256 | 334K | 0.777 | 0.372 | 1 |
| 9 | GRU h=128 buy_wt=1.0 | 120K | 0.759 | **0.401** | 1 |
| **10** | **MLP baseline** | **38K** | **0.807** | 0.356 | 100 |

**Key metric**: F1 score (harmonic mean of precision and recall for the BUY class), since raw accuracy is misleading when 81% of labels are HOLD.

#### Key Findings

1. **Severe GRU overfitting**: All GRU models reached >99% train accuracy by epoch 20–30 but peaked on the test set at epoch 1. The GRU memorizes day-specific sequential patterns (price trajectories, volume curves) that don't generalize across days.

2. **The MLP paradox**: The memoryless MLP achieved the *highest* test accuracy (0.807) and was *still improving* at epoch 100. Because it can't memorize temporal patterns, it is forced to learn features that generalize — a textbook case of inductive bias helping generalization.

3. **Class weighting matters**: Full inverse-frequency BUY weighting (Run 9) produced the highest peak F1 = 0.401, confirming that emphasizing the minority class helps the model learn when to trade.

4. **Why cross-day generalization is hard**: Each trading day has unique price levels, volatility regimes, and volume profiles. The VWAP baseline agent's decisions are driven by each day's volume curve, which differs significantly day-to-day.

---

### Track B: Reinforcement Learning (JaxMARL-HFT)

#### What Is RL and Why Use It?

Behavior cloning is limited by the expert it imitates — the student can never outperform the teacher. **Reinforcement Learning (RL)** removes this ceiling: instead of copying an expert, the agent learns by trial and error, receiving **reward signals** that measure execution quality. Over millions of interactions with a simulated market, the agent can discover strategies that no rule-based expert encodes.

#### The Framework: JaxMARL-HFT

The team adopted **JaxMARL-HFT**, a GPU-accelerated multi-agent RL framework built on JAX. Key characteristics:

- **Vectorized environments**: 4,096 copies of the trading environment run in parallel on the GPU, generating experience at massive throughput
- **End-to-end JIT compilation**: the entire training loop (environment step → policy forward pass → gradient update) is compiled into a single XLA program, eliminating Python overhead
- **LOBSTER integration**: the framework natively loads LOBSTER L5 data and replays it as a realistic market simulation

#### Environment Design

The simulated environment replays real AAPL LOBSTER data and presents the agent with a task:

| Parameter | Value |
|-----------|-------|
| Stock | AAPL |
| Action space | Binary: **execute 10 shares** or **hold** |
| Task size | 600 total shares to execute per episode |
| Episode length | 64 steps |
| Market replay | 100 real LOBSTER messages per simulation step |
| Observation | VWAP-engineered features (volume ratios, time fractions, book state) |
| Reward | VWAP tracking — penalizes deviation from benchmark VWAP |
| Doom penalty | 5 — penalty if shares are not fully executed by episode end |

#### Training Algorithm: IPPO

The model is an **ActorCriticRNN** (GRU backbone, 128-dim hidden state) trained with **IPPO (Independent Proximal Policy Optimization)**:

- **PPO** is a policy gradient algorithm that updates the agent's policy in small, stable steps using a "clipped" objective function that prevents catastrophic policy changes
- **Independent** means each agent type learns its own policy (relevant for the multi-agent setup, though here there is effectively one execution agent)

Training budget: **20 million timesteps** across 38 update steps. Each update collects 126 steps × 4,096 environments = ~516K experiences before computing gradients.

#### Training Progression

| Update Step | Avg Reward | Trend |
|:-----------:|:----------:|-------|
| 0 | −0.749 | Starting — executing at prices far from VWAP |
| 10 | −0.664 | Learning — beginning to time trades better |
| 20 | −0.566 | Steady improvement |
| 33 | −0.427 | **Best single step** |
| 38 (final) | −0.498 | Final — **33% improvement** from initial |

The reward trend shows clear learning: the agent progressively discovers more effective execution timing.

#### Evaluation Result

After training, a custom evaluation script ran the agent through 4 episodes using greedy (no exploration) actions and measured VWAP slippage:

> **Average VWAP Slippage: 0.5028 basis points**

This is an outstanding result. For context:
- 1 basis point = 0.01% of the stock price
- 0.50 bps means the agent's average execution price was within **0.005%** of the perfect VWAP benchmark
- Institutional trading desks generally consider slippage under 1 bps to be excellent execution quality

#### Extended Training Experiments

Beyond the initial single-day training, several extended experiments were conducted:

- **Multi-day training (9 training days, 2 test days)**: Initial runs resulted in "all-HOLD" policies. The agent learned to do nothing and accept the doom penalty, which was set to 0 in an early configuration error.
- **Doom penalty fix + exploration boost**: Increasing the doom penalty to 5–10 and entropy coefficient to 0.01, with 251 update steps (9+ hours of training), the agent finally began taking BUY actions with **58.9% precision** and 5.98 bps slippage — a breakthrough showing multi-day RL is feasible but requires careful tuning.
- **TPU training**: The behavior cloning pipeline was also successfully run on Cloud TPU VMs (4-core), demonstrating hardware portability.

---

## Comparison Across All Parts

| Dimension | Part 1 | Part 2 | Part 3 | Part 4 |
|-----------|--------|--------|--------|--------|
| **Agent type** | LLM (one-shot analysis) | LLM (sequential decisions) | Trained DNN | Trained RNN / RL |
| **Data** | GOOG Level-1, 10 rows | GOOG Level-1, 10K rows | GOOG Level-1, 6h | AAPL Level-5, 11 days |
| **Decisions** | 1 | 10 | 720 | 64 per episode × millions |
| **Latency** | ~2s per call | ~1–2s per step | <1ms | <1ms |
| **Best VWAP result** | N/A | +0.0 bps (single run) | N/A (TWAP: 100%, VWAP: 73.6% acc) | **+0.50 bps** (RL) |
| **Key insight** | LLMs can interpret orderbook data | LLMs can be trading agents, but are slow and non-deterministic | Supervised DNNs can replicate simple strategies; class imbalance is a challenge | GRUs overfit cross-day; RL discovers robust strategies |

## Conclusions

1. **LLMs are a useful starting point** for understanding trading problems and prototyping strategies, but they are too slow and unpredictable for production execution.

2. **Behavior cloning works for simple strategies** (TWAP is perfectly learnable) but struggles with volume-dependent strategies (VWAP) across different market days — the cross-day generalization problem is real and significant.

3. **Recurrence is a double-edged sword**: GRUs can capture temporal patterns but are prone to overfitting on day-specific sequences. The memoryless MLP actually generalized better in cross-day evaluation.

4. **Reinforcement learning is the most promising approach**: by learning from reward signals in a simulated environment, the RL agent achieves the best execution quality (0.50 bps slippage) without needing to generalize from historical expert labels.

5. **The JAX ecosystem is production-ready**: from Flax NNX models to JIT-compiled training loops to 4,096-way parallelized RL environments, JAX proved to be a high-performance foundation for financial ML.
