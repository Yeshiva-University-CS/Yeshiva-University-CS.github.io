# Execution Simulation — Output Log

## Configuration

| Parameter | Value |
|:---|:---|
| **Ticker** | GOOG |
| **Date** | 2012-06-21 |
| **Side** | BUY |
| **Total Shares** | 500 |
| **Order Size** | 100 shares / trade |
| **Horizon** | 10,000 data points |
| **Gemini Steps** | 10 |
| **Time Window** | 34,200s → 37,575s (3,375s total) |
| **Model** | gemini-2.5-flash |

---

## Benchmarks (over horizon slice)

| Metric | Price |
|:---|---:|
| **TWAP** | $576.1359 |
| **VWAP** | $576.3193 |

---

## Gemini Prompt Templates

### TWAP Prompt

```
You are an AI trading agent executing a TWAP (Time-Weighted Average Price) order.

Current State:
- Current Time: {current_time} seconds from market open
- Current Market Price: ${current_price}
- Total Shares to Buy: {total_shares}
- Shares Already Bought: {shares_held}
- Shares Remaining to Buy: {shares_remaining}
- Time Remaining: {time_remaining} seconds

Last Executed Trade:
{last_trade_str}

Constraints:
- You can only buy 100 shares at a time
- or you can HOLD

Goal:
- Spread purchases evenly over the time allotted so your average execution price tracks the market TWAP.
- Avoid executing trades too close together — use the time since the last trade to judge pacing.

Respond with ONLY a single integer: the number of shares to buy right now (0 to hold).
No explanation, no units, just the integer.
```

### VWAP Prompt

```
You are an AI trading agent executing a VWAP (Volume-Weighted Average Price) order.

Current State:
- Current Time: {current_time} seconds from market open
- Current Market Price: ${current_price}
- Total Shares to Buy: {total_shares}
- Shares Already Bought: {shares_held}
- Shares Remaining to Buy: {shares_remaining}
- Time Remaining: {time_remaining} seconds

VWAP Schedule (volume-based pacing):
- Market Volume Traded So Far: {volume_fraction}% of total horizon volume
- Shares You Should Have Bought By Now: {shares_on_vwap_schedule}
- Schedule Deficit: {vwap_deficit} shares (positive = behind, negative = ahead)

Last Executed Trade:
{last_trade_str}

Constraints:
- You can only buy 100 shares at a time
- or you can HOLD

Goal:
- Pace your purchases proportionally to market volume activity, not time.
- When market volume is high, you should be more active. When quiet, ease off.
- If your deficit is large (you are behind the volume schedule), consider buying now.
- If you are ahead of the volume schedule or just traded recently, HOLD.

Respond with ONLY a single integer: the number of shares to buy right now (0 to hold).
No explanation, no units, just the integer.
```

---

## Run 1 — TWAP Strategy

### Trade Log

| Step | Time (s) | Mid Price | Shares Rem. | Action | Exec Price |
|---:|---:|---:|---:|:---|---:|
| 0 | 34,200 | $579.82 | 500 | ✅ BUY 100 | $580.23 |
| 1,246 | 34,538 | $577.48 | 400 | — HOLD | — |
| 3,827 | 34,875 | $575.83 | 400 | ✅ BUY 100 | $575.97 |
| 4,292 | 35,213 | $576.58 | 300 | — HOLD | — |
| 4,981 | 35,550 | $576.36 | 300 | ✅ BUY 100 | $576.50 |
| 5,645 | 35,888 | $576.58 | 200 | — HOLD | — |
| 6,488 | 36,225 | $575.62 | 200 | ✅ BUY 100 | $575.78 |
| 7,677 | 36,563 | $575.31 | 100 | — HOLD | — |
| 8,744 | 36,900 | $575.44 | 100 | ✅ BUY 100 | $575.54 |

### Results

| Metric | Value |
|:---|---:|
| **Shares Executed** | 500 / 500 ✅ |
| **Avg Execution Price** | $576.8040 |
| **Benchmark TWAP** | $576.1359 |
| **Slippage** | +$0.6681 (+11.6 bps) |
| **Trades Executed** | 5 of 10 steps |

---

## Run 2 — VWAP Strategy

### Trade Log

| Step | Time (s) | Mid Price | Shares Rem. | Action | Exec Price |
|---:|---:|---:|---:|:---|---:|
| 0 | 34,200 | $579.82 | 500 | — HOLD | — |
| 1,246 | 34,538 | $577.48 | 500 | ✅ BUY 100 | $577.81 |
| 3,827 | 34,875 | $575.83 | 400 | ✅ BUY 100 | $575.97 |
| 4,292 | 35,213 | $576.58 | 300 | — HOLD | — |
| 4,981 | 35,550 | $576.36 | 300 | ✅ BUY 100 | $576.50 |
| 5,645 | 35,888 | $576.58 | 200 | — HOLD | — |
| 6,488 | 36,225 | $575.62 | 200 | ✅ BUY 100 | $575.78 |
| 7,677 | 36,563 | $575.31 | 100 | — HOLD | — |
| 8,744 | 36,900 | $575.44 | 100 | ✅ BUY 100 | $575.54 |

### Results

| Metric | Value |
|:---|---:|
| **Shares Executed** | 500 / 500 ✅ |
| **Avg Execution Price** | $576.3200 |
| **Benchmark VWAP** | $576.3193 |
| **Slippage** | +$0.0007 (+0.0 bps) |
| **Trades Executed** | 5 of 10 steps |

---

## Strategy Comparison

| Metric | TWAP | VWAP |
|:---|---:|---:|
| **Avg Execution Price** | $576.8040 | $576.3200 |
| **Benchmark** | $576.1359 | $576.3193 |
| **Slippage ($)** | +$0.6681 | +$0.0007 |
| **Slippage (bps)** | +11.6 | +0.0 |