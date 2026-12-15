# Experiment Log — Part 4: RNN Behavior Cloning (AAPL LOBSTER L5)

## Column Definitions

| Column | Description |
|--------|-------------|
| `run_id` | Experiment ID |
| `name` | Short experiment name |
| `date` | Date (YYYY-MM-DD) |
| `dataset` | Which dataset was used |
| `strategy` | `vwap` or `twap` |
| `arch` | Model architecture |
| `hidden_dim` | GRU/MLP hidden size |
| `fc_dim` | Embedding dimension |
| `seq_len` | RNN sequence length |
| `lr` | Learning rate |
| `epochs` | Training epochs |
| `batch_size` | Batch size |
| `buy_wt` | BUY_WEIGHT_SCALE |
| `dropout` | Dropout rate |
| `n_params` | Parameter count |
| `train_days` | # training days |
| `test_days` | # test days |
| `test_acc` | Final test accuracy |
| `test_prec` | Test BUY precision |
| `test_rec` | Test BUY recall |
| `test_f1` | Test BUY F1 |
| `best_f1` | Best test F1 (any epoch) |
| `best_ep` | Epoch of best F1 |
| `time_s` | Training time (seconds) |
| `notes` | Observations |

---

## Experiment Runs

> [!WARNING]
> **Horizon Shift for Cross-Framework Alignment**
> On 2026-03-25, the execution horizon was successfully aligned between the Part 4 Behavior Cloning suite and the JaxMARL-HFT RL suite to enable perfect cross-framework evaluation. All models training after Run #10 are parameterized to a unified **30-minute execution window** targeting **1,200 shares** (which perfectly preserves the execution density of the legacy 6-hour/14,400 share benchmark).
> 
> **Observation Space & Timing Discrepancies**
> While horizons are aligned, be aware the two frameworks still differ in their market observation perspectives:
> - **Clock Time vs Event Time**: Part 4 (RNN) evaluates decisions exactly every 10 wall-clock seconds. JaxMARL (RL) evaluates exactly every 100 LOBSTER messages (event time).
> - **Features**: Part 4 uses 33 hand-engineered, custom Z-score normalized features. JaxMARL uses its own internal `"vwap_engineered"` state space.

| run_id | name | date | dataset | strategy | arch | hidden_dim | fc_dim | seq_len | lr | epochs | batch_size | buy_wt | dropout | n_params | train_days | test_days | test_acc | test_prec | test_rec | test_f1 | best_f1 | best_ep | time_s | notes |
|--------|------|------|---------|----------|------|------------|--------|---------|-----|--------|------------|--------|---------|----------|------------|-----------|----------|-----------|----------|---------|---------|---------|--------|-------|
| 1 | gru default | 2026-03-12 | AAPL LOBSTER Single Day | volume | gru | 128 | 128 | 64 | 0.0003 | 5 | 32 | 0.5 | 0.1 | 120,322 | 1 | 0 | 0.9236 | 0.8479 | 0.7210 | 0.7793 | 0.7793 | 5 | 34 |  using different DS|
| 1 | baseline GRU | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 64 | 64 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 31,490 | 9 | 2 | 0.7463 | 0.2734 | 0.2185 | 0.2429 | 0.2661 | 10 | 127 |  |
| 2 | GRU hidden=128 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.7689 | 0.3190 | 0.2118 | 0.2546 | 0.3192 | 1 | 143 |  |
| 3 | GRU 2-layer | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru_2layer | 128 | 128 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 219,266 | 9 | 2 | 0.7548 | 0.2962 | 0.2299 | 0.2589 | 0.3073 | 1 | 187 |  |
| 4 | GRU seq=32 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 32 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.7593 | 0.3241 | 0.2362 | 0.2732 | 0.3079 | 1 | 103 |  |
| 5 | GRU seq=128 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 128 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.7606 | 0.2879 | 0.2249 | 0.2526 | 0.2751 | 1 | 186 |  |
| 6 | GRU lr=1e-3 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.001 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.7473 | 0.2733 | 0.2147 | 0.2405 | 0.3299 | 1 | 112 |  |
| 7 | GRU lr=1e-4 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.0001 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.7547 | 0.2886 | 0.2161 | 0.2472 | 0.3063 | 10 | 114 |  |
| 8 | GRU hidden=256 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 256 | 128 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 333,698 | 9 | 2 | 0.7772 | 0.2902 | 0.1354 | 0.1846 | 0.3717 | 1 | 160 |  |
| 9 | GRU buy_wt=1.0 | 2026-03-12 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.0003 | 100 | 32 | 1.0 | 0.1 | 120,322 | 9 | 2 | 0.7585 | 0.2997 | 0.2216 | 0.2548 | 0.4013 | 1 | 114 |  |
| 10 | MLP baseline | 2026-03-12 | AAPL LOBSTER 11-days | volume | mlp | 128 | 128 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 38,402 | 9 | 2 | 0.8068 | 0.4697 | 0.2869 | 0.3562 | 0.3562 | 100 | 67 |  |
| JaxHFT | JaxMARL-HFT | 2026-03-24 | AAPL LOBSTER 2012 | volume | IPPO-GRU | 128 | 128 | 126 | 0.001 | 38 | 4096 | N/A | N/A | N/A | 1 | 1 | 0.7229 | 0.8715 | 0.7982 | 0.8333 | 0.8333 | 38 | N/A | Evaluated 64 episodes on training day |
| JaxHFT-v2 | JaxMARL-HFT Retrain | 2026-03-26 | AAPL LOBSTER 9-days | volume | IPPO-GRU | 128 | 128 | 126 | 0.001 | 38 | 4096 | N/A | N/A | N/A | 9 | 2 | 0.0008 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | N/A | N/A | Full retrain from scratch on 4x A6000 GPUs. VWAP slippage=1.1087 bps on 2 held-out days. Agent learned all-HOLD policy (doom_price_penalty=0 in exec_maxalpha_vwap config vs penalty=5 in original). The reason slippage is fairly low is probably luck of the draw when the model dumped all the shares at the end |
| flowing-cherry-7 | JaxHFT-v3 | 2026-03-26 | AAPL LOBSTER 9-days | volume | IPPO-GRU | 128 | 128 | 126 | 0.001 | 38 | 4096 | N/A | N/A | N/A | 9 | 2 | 0.0008 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | N/A | 5040 (1hr 24min) | Full retrain with doom_price_penalty=5 and WandB logging to zemankow-yeshiva-university/v4_Exec_FixedQuantsComplex_Ablations. VWAP slippage=3.95 bps at step 38. Classification Accuracy=0.0008 (all-HOLD). Final avg_reward_EXE=-0.28. Model is still converging — more steps needed for meaningful behavior. |
| balmy-water-8 | JaxMARL-HFT Exploration Boost | 2026-03-27 | AAPL LOBSTER 9-days | volume | IPPO-GRU | 128 | 128 | 126 | 0.001 | 251 | 4096 | N/A | N/A | N/A | 9 | 2 | 0.0268 | 0.5889 | 0.0264 | 0.0505 | 0.0505 | N/A | 33374 (9hr 16min) | **Breakthrough:** Agent started taking buy actions (14,056 total) with **58.9% precision**. VWAP slippage=5.98 bps. Final reward=-0.127. High entropy (0.01) and penalty (10) successfully broke the HODL plateau. |
| 11 | gru tpu | 2026-03-27 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.0003 | 10 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.8793 | 0.1018 | 0.1163 | 0.1085 | 0.1085 | 10 | 7 | First successful run on Cloud TPU VM (4x cores). Training time highly optimized. |
| 12 | gru tpu | 2026-03-27 | AAPL LOBSTER 11-days | volume | gru | 128 | 128 | 64 | 0.0003 | 100 | 32 | 0.5 | 0.1 | 120,322 | 9 | 2 | 0.9004 | 0.1133 | 0.0846 | 0.0969 | 0.1996 | 40 | 17 | 100-epoch TPU full run with WandB logging. Best F1=0.1996. |
