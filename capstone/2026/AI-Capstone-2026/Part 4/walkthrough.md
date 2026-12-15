# Part 4 Walkthrough: RNN Behavior Cloning on AAPL LOBSTER L5

## What Was Built

Three new files in `Part 4/` implement a full behavior cloning pipeline using Flax NNX:

| File | Purpose |
|------|---------|
| [data_pipeline_l5.py](file:///home/mango/capstone/AI-Capstone-2026/Part%204/data_pipeline_l5.py) | Loads 11 AAPL trading days, engineers 33 L5 features, generates VWAP labels, builds sequences |
| [models.py](file:///home/mango/capstone/AI-Capstone-2026/Part%204/models.py) | Three NNX architectures: [ActorRNN](file:///home/mango/capstone/AI-Capstone-2026/Part%204/models.py#30-119) (1-layer GRU), [ActorRNN2Layer](file:///home/mango/capstone/AI-Capstone-2026/Part%204/models.py#125-187), [MLPActor](file:///home/mango/capstone/AI-Capstone-2026/Part%204/models.py#193-240) |
| [train_rnn_bc.py](file:///home/mango/capstone/AI-Capstone-2026/Part%204/train_rnn_bc.py) | Training loop with weighted cross-entropy, hyperparameter sweep, experiment logging |

**Dependencies updated**: Flax 0.7→0.10.6 (enables NNX), JAX 0.4→0.5.3 (CUDA GPU support)

---

## Dataset

- **Source**: 11 AAPL trading days from LOBSTER L5 (2012–2021)
- **Split**: 9 days train (5,913 sequences) / 2 days test (1,314 sequences)
- **Features**: 33 per timestep (20 raw L5 book + 9 engineered + 4 execution-state)
- **Labels**: Binary HOLD (0) / BUY (1) from VWAP baseline agent
- **Label balance**: ~81% HOLD / ~19% BUY (class-imbalanced)

---

## Sweep Results (10 Experiments)

All runs: VWAP strategy, 100 epochs, batch_size=32, dropout=0.1

| Run | Config | Params | Test Acc | Best F1 | Best Ep | Time |
|-----|--------|--------|----------|---------|---------|------|
| 1 | GRU h=64 | 31K | 0.746 | **0.266** | 10 | 127s |
| 2 | GRU h=128 | 120K | 0.769 | **0.319** | 1 | 143s |
| 3 | 2-layer GRU h=128 | 219K | 0.755 | **0.307** | 1 | 187s |
| 4 | GRU h=128 seq=32 | 120K | 0.759 | **0.308** | 1 | 103s |
| 5 | GRU h=128 seq=128 | 120K | 0.761 | **0.275** | 1 | 186s |
| 6 | GRU h=128 lr=1e-3 | 120K | 0.747 | **0.330** | 1 | 112s |
| 7 | GRU h=128 lr=1e-4 | 120K | 0.755 | **0.306** | 10 | 114s |
| 8 | GRU h=256 | 334K | 0.777 | **0.372** | 1 | 160s |
| 9 | GRU h=128 buy_wt=1.0 | 120K | 0.759 | **0.401** | 1 | 114s |
| **10** | **MLP baseline** | **38K** | **0.807** | **0.356** | **100** | **67s** |

---

## Key Findings

### 1. Severe overfitting across all GRU models
All GRU runs reach >99% train accuracy by epoch 20–30 but plateau at ~74-78% test accuracy. The best test F1 consistently occurs at **epoch 1** — immediately after the first pass through the data — and then degrades as the model memorizes training patterns.

> [!IMPORTANT]
> The F1 metric (which balances precision and recall for the minority BUY class) peaks very early and then declines. This means the models are overfitting to day-specific patterns rather than learning generalizable VWAP execution logic.

### 2. MLP outperforms GRU on cross-day generalization
Surprisingly, the **MLP baseline (Run 10)** achieves the best final test metrics:
- **Test Acc = 0.807** (highest across all runs)
- **Precision = 0.470** (highest — fewest false BUY predictions)
- **F1 = 0.356** at epoch 100 and *still improving*

The MLP overfits far less than the GRU because it processes each timestep independently — it can't memorize sequential patterns specific to individual trading days.

### 3. Higher BUY weight improves early F1
**Run 9** (buy_weight_scale=1.0, full inverse-frequency weighting) achieved the highest *peak* F1 = **0.401** at epoch 1. This suggests the class weighting helps the model learn the BUY signal faster, even though it still overfits later.

### 4. Architecture and hyperparameter effects

| Factor | Effect on test F1 |
|--------|-------------------|
| Hidden dim (64→128→256) | Larger models overfit faster, best peak F1 increases but final F1 can be worse |
| Sequence length (32→64→128) | Shorter sequences (32) slightly better — less room for day-specific memorization |
| GRU layers (1→2) | No improvement — deeper model overfits more |
| Learning rate | lr=1e-3 peaks slightly higher F1 (0.330 vs 0.319) but decays faster |
| BUY weight scale (0.5→1.0) | Higher weight → better early BUY recall → higher peak F1 |

### 5. The generalization challenge
VWAP behavior cloning across different market days is **fundamentally harder** than within-day prediction (where Part 3's MLP achieved 0.736 accuracy on the same GOOG day). The test days (2019-03-27, 2021-07-13) likely have different market microstructure (volatility, volume profiles, tick patterns) than the training days, making pattern transfer difficult.

---

## Comparison to Part 3

| Metric | Part 3 (MLP on GOOG, within-day) | Part 4 (GRU on AAPL, cross-day) | Part 4 (MLP on AAPL, cross-day) |
|--------|-----------------------------------|----------------------------------|----------------------------------|
| Test Acc | 0.736 | 0.746–0.777 | **0.807** |
| Best F1 | — | 0.266–0.401 | **0.356** |
| Train/Test split | Chronological (same day) | Day-level (different days) | Day-level (different days) |

---

## Next Steps
- **Early stopping**: All GRU models would benefit from stopping at epoch 1–10 based on validation F1
- **Regularization**: Increase dropout, add weight decay, or use data augmentation
- **Feature normalization per-day**: Remove day-specific price level effects so the model focuses on relative features
- **RL fine-tuning**: Use the BC-pretrained GRU as initialization for RL training with AlphaTrade
