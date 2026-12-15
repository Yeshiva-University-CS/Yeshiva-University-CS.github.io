# Experiment Log — Part 3: DNN Behavior Cloning (VWAP / TWAP)

## Column Definitions

| Column | Description |
|--------|-------------|
| `run_id` | Integer experiment group ID (rows with the same ID belong to one experiment) |
| `name` | Short human-readable name for the experiment group |
| `date` | Date the run was executed (YYYY-MM-DD) |
| `ran_by` | Initials or name of person who ran it |
| `task` | Execution task: `vwap` or `twap` |
| `agent` | Agent type: `VWAP baseline`, `TWAP baseline`, or a DNN variant description |
| `model` | Model architecture / script used (e.g. `SimpleDNN`, `—` for baselines) |
| `horizon` | Number of decision steps used (e.g. 100 for the competition scenario, 720 for full 6 h) |
| `target_qty` | Total shares to execute |
| `order_size` | Batch size per trade (shares per order) |
| `direction` | `buy` or `sell` |
| `epochs` | Training epochs (blank for baselines) |
| `hidden_size` | DNN hidden layer width (blank for baselines) |
| `holdout_frac` | Fraction of data held out as chronological test set |
| `test_acc` | Classification accuracy on the held-out test set (blank for baselines) |
| `fill_rate` | Fraction of `target_qty` actually executed (e.g. `100%`) |
| `slippage_bps` | Price deviation from benchmark in basis points (+ve = worse, −ve = better) |
| `adj_slippage_bps` | Slippage adjusted for unfilled quantity (remainder assumed executed at end-of-day bid/ask) |
| `cmd_line` | Command used to run the experiment (if non-default) |
| `commit` | Git commit hash at time of run |
| `notes` | Any other relevant observations |

> **Slippage sign convention**: negative bps = we got a *better* price than the benchmark (good for buyer); positive bps = we paid *more* than the benchmark (bad for buyer). For evaluation we care about |slippage|.
>
> **adj_slippage_bps**: if `fill_rate < 100%`, the unfilled remainder is assumed to trade at the end-of-day ask (for buys) or bid (for sells) and folded into the slippage calculation.
>
> **Competition scenario**: buy 500 shares, order_size = 100, horizon = 100 steps (first 100 data-points of the day, i.e. ~50 min of 30-second ticks).

---

## Experiment Runs

| run_id | name | date | ran_by | task | agent | model | horizon | target_qty | order_size | direction | epochs | hidden_size | holdout_frac | test_acc | fill_rate | slippage_bps | adj_slippage_bps | cmd_line | commit | notes |
|--------|------|------|--------|------|-------|-------|---------|------------|------------|-----------|--------|-------------|--------------|----------|-----------|--------------|------------------|----------|--------|-------|
| 1 | baseline sanity check | 2026-03-10 | ZM | vwap | VWAP baseline | — | 720 | 14400 | 100 | buy | — | — | — | — | 100% | | | | | Full 6h horizon; 720 rows generated (HOLD=576 BUY=144); data-generator2.py |
| 1 | baseline sanity check | 2026-03-10 | ZM | twap | TWAP baseline | — | 720 | 14400 | 100 | buy | — | — | — | — | 100% | | | | | Full 6h horizon; 720 rows generated (HOLD=576 BUY=144); data-generator2.py |
| 2 | DNN behavior cloning — initial run | 2026-03-10 | ZM | vwap | SimpleDNN | SimpleDNN (3-layer MLP + LayerNorm + Dropout) | 720 | 14400 | 100 | buy | 300 | 64 | 0.20 | 0.736 | — | — | — | `uv run .\run-dnn.py` | | Train 576 rows / Test 144 rows; BUY_WEIGHT_SCALE=0.5; lr=1e-3; HOLD precision/recall perfect, some BUY misses |
| 2 | DNN behavior cloning — initial run | 2026-03-10 | ZM | twap | SimpleDNN | SimpleDNN (3-layer MLP + LayerNorm + Dropout) | 720 | 14400 | 100 | buy | 300 | 64 | 0.20 | 1.000 | — | — | — | `uv run .\run-dnn.py` | | Train 576 rows / Test 144 rows; Perfect accuracy — TWAP is deterministic/time-paced so trivially learnable |
