"""
Build behavior-cloning datasets (TWAP/VWAP) from a LOBSTER day using:
- Horizon: first 2 hours
- Decision interval: every 5 minutes
- Order: 600 shares
- Batch size: 100 shares

It loads your professor's BaselineAgent from an absolute path via importlib.

Outputs:
- bc_twap_2h_5m.csv
- bc_vwap_2h_5m.csv
"""

import os
import glob
import importlib.util
from dataclasses import dataclass
from typing import Tuple

import numpy as np
import pandas as pd

SCALE_PRICE = 10000.0


# -----------------------------
# Config
# -----------------------------
@dataclass
class RunConfig:
    lobster_day_dir: str
    baseline_agent_py: str

    horizon_secs: int = 2 * 60 * 60      # 2 hours
    step_secs: int = 5 * 60              # 5 minutes
    total_qty: int = 600
    batch_size: int = 100
    direction: str = "buy"               # "buy" or "sell"

    use_limit_orders: bool = False
    aggression_factor: float = 1.0
    verbose_baseline: bool = False


# -----------------------------
# Dynamic import (absolute path)
# -----------------------------
def load_baseline_agent_class(baseline_agent_py: str):
    if not os.path.exists(baseline_agent_py):
        raise FileNotFoundError(f"baseline_agent.py not found: {baseline_agent_py}")

    spec = importlib.util.spec_from_file_location("baseline_agent", baseline_agent_py)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module spec from: {baseline_agent_py}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, "BaselineAgent"):
        raise AttributeError("baseline_agent.py does not define BaselineAgent")

    return module.BaselineAgent


# -----------------------------
# LOBSTER loading
# -----------------------------
def load_lobster_day(data_dir: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    msg_files = glob.glob(os.path.join(data_dir, "*message*.csv"))
    ob_files = glob.glob(os.path.join(data_dir, "*orderbook*.csv"))

    if not msg_files or not ob_files:
        raise FileNotFoundError(f"LOBSTER message/orderbook files not found in: {data_dir}")

    msg_cols = ["Time", "Type", "OrderID", "Size", "Price", "Direction"]
    messages = pd.read_csv(msg_files[0], header=None, names=msg_cols)
    orderbook = pd.read_csv(ob_files[0], header=None)

    # Level-1 book columns
    orderbook.rename(
        columns={0: "Ask_Price_1", 1: "Ask_Size_1", 2: "Bid_Price_1", 3: "Bid_Size_1"},
        inplace=True,
    )

    # Scale prices
    messages["Price"] = messages["Price"] / SCALE_PRICE
    orderbook["Ask_Price_1"] = orderbook["Ask_Price_1"] / SCALE_PRICE
    orderbook["Bid_Price_1"] = orderbook["Bid_Price_1"] / SCALE_PRICE

    # Align lengths
    n = min(len(messages), len(orderbook))
    messages = messages.iloc[:n].reset_index(drop=True)
    orderbook = orderbook.iloc[:n].reset_index(drop=True)

    return messages, orderbook


# -----------------------------
# Dataset builder (2h horizon, 5m steps)
# -----------------------------
def build_2hr_5min_dataset(
    messages: pd.DataFrame,
    orderbook: pd.DataFrame,
    BaselineAgent,
    strategy: str,                 # "time" (TWAP) or "volume" (VWAP)
    horizon_secs: int,
    step_secs: int,
    total_qty: int,
    batch_size: int,
    direction: str,
    use_limit_orders: bool,
    aggression_factor: float,
    verbose_baseline: bool,
) -> pd.DataFrame:
    # --- Restrict to first horizon ---
    t0 = float(messages["Time"].iloc[0])
    t_end = t0 + float(horizon_secs)

    mask = messages["Time"] <= t_end
    messages_ = messages.loc[mask].reset_index(drop=True)
    orderbook_ = orderbook.loc[mask].reset_index(drop=True)

    if len(messages_) < 10:
        raise ValueError("Not enough data in the first 2 hours slice.")

    # --- Cumulative volume (for VWAP pacing + feature) ---
    trade_mask = messages_["Type"].isin([4, 5])
    trade_sizes = messages_["Size"].where(trade_mask, 0).astype(np.int64)
    cum_volume = trade_sizes.cumsum().to_numpy(dtype=np.int64)
    final_vol = int(cum_volume[-1]) if len(cum_volume) else 1
    if final_vol <= 0:
        final_vol = 1

    # --- Decision times: every 5 minutes within horizon ---
    decision_times = t0 + np.arange(0, horizon_secs, step_secs, dtype=np.int64)
    total_steps = len(decision_times)  # expected: 24

    # Initialize agent
    agent = BaselineAgent(
        strategy=strategy,
        total_qty=total_qty,
        batch_size=batch_size,
        total_steps=total_steps,
        use_limit_orders=use_limit_orders,
        aggression_factor=aggression_factor,
        verbose=verbose_baseline,
    )
    agent.reset()

    # Index helper: last row <= decision time
    times = messages_["Time"].to_numpy(dtype=np.float64)

    remaining_qty = total_qty
    mid_prev = None

    rows = []

    for k, t_dec in enumerate(decision_times):
        idx = int(np.searchsorted(times, t_dec, side="right") - 1)
        if idx < 0:
            continue

        bid = float(orderbook_.loc[idx, "Bid_Price_1"])
        ask = float(orderbook_.loc[idx, "Ask_Price_1"])
        if bid <= 0 or ask <= 0:
            continue

        mid = (bid + ask) / 2.0
        spread = ask - bid
        bid_sz = float(orderbook_.loc[idx, "Bid_Size_1"])
        ask_sz = float(orderbook_.loc[idx, "Ask_Size_1"])
        imbalance = (bid_sz - ask_sz) / (bid_sz + ask_sz + 1e-9)

        mid_ret = 0.0 if (mid_prev is None or mid_prev <= 0) else float(np.log(max(mid, 1e-9) / mid_prev))

        market_volume = int(cum_volume[idx])
        volume_frac = market_volume / float(final_vol)

        time_frac = (k + 1) / float(total_steps)
        time_remaining_pct = 1.0 - time_frac

        action, action_str = agent.get_action(
            features={},  # baseline doesn't actually use these
            remaining_qty=remaining_qty,
            time_remaining_pct=time_remaining_pct,
            direction=direction,
            market_volume=market_volume,
        )

        # Binary label: BUY vs HOLD (or SELL vs HOLD if direction="sell")
        if direction == "buy":
            label = 1 if action in (1, 3) else 0  # MARKET_BUY or LIMIT_BUY
        else:
            label = 1 if action in (2, 4) else 0  # MARKET_SELL or LIMIT_SELL

        # Feature vector columns (start simple; you can add more later)
        # These are the columns you'll feed to the DNN.
        rows.append({
            "strategy": strategy,
            "k": k,
            "t_decision": float(t_dec),
            "row_idx": idx,

            "time_frac": float(time_frac),
            "time_remaining_pct": float(time_remaining_pct),

            "remaining_qty": int(remaining_qty),
            "remaining_frac": float(remaining_qty / float(total_qty)),

            "market_volume": int(market_volume),
            "volume_frac": float(volume_frac),

            "bid": float(bid),
            "ask": float(ask),
            "mid": float(mid),
            "spread": float(spread),
            "imbalance": float(imbalance),
            "mid_ret": float(mid_ret),

            "action": int(action),
            "action_str": action_str,
            "label": int(label),
        })

        # Update execution state based on label
        if label == 1 and remaining_qty > 0:
            remaining_qty = max(0, remaining_qty - batch_size)

        mid_prev = mid

        if remaining_qty == 0:
            break

    df = pd.DataFrame(rows)
    if df.empty:
        raise ValueError("No rows generated (check your time window and data).")

    return df


def main():
    # -----------------------------
    # Fill these two paths in
    # -----------------------------
    cfg = RunConfig(
        lobster_day_dir=r"../Datasets/LOBSTER_SampleFile_GOOG_2012-06-21_1",
        baseline_agent_py=r"baseline_agent.py",
    )

    BaselineAgent = load_baseline_agent_class(cfg.baseline_agent_py)

    messages, orderbook = load_lobster_day(cfg.lobster_day_dir)

    # Build TWAP dataset (strategy="time")
    df_twap = build_2hr_5min_dataset(
        messages, orderbook, BaselineAgent,
        strategy="time",
        horizon_secs=cfg.horizon_secs,
        step_secs=cfg.step_secs,
        total_qty=cfg.total_qty,
        batch_size=cfg.batch_size,
        direction=cfg.direction,
        use_limit_orders=cfg.use_limit_orders,
        aggression_factor=cfg.aggression_factor,
        verbose_baseline=cfg.verbose_baseline,
    )
    out_twap = "bc_twap_2h_5m.csv"
    df_twap.to_csv(out_twap, index=False)

    # Build VWAP dataset (strategy="volume")
    df_vwap = build_2hr_5min_dataset(
        messages, orderbook, BaselineAgent,
        strategy="volume",
        horizon_secs=cfg.horizon_secs,
        step_secs=cfg.step_secs,
        total_qty=cfg.total_qty,
        batch_size=cfg.batch_size,
        direction=cfg.direction,
        use_limit_orders=cfg.use_limit_orders,
        aggression_factor=cfg.aggression_factor,
        verbose_baseline=cfg.verbose_baseline,
    )
    out_vwap = "bc_vwap_2h_5m.csv"
    df_vwap.to_csv(out_vwap, index=False)

    print(f"Saved: {out_twap} ({len(df_twap)} rows)")
    print(df_twap["label"].value_counts(dropna=False).rename("TWAP label counts"))
    print()
    print(f"Saved: {out_vwap} ({len(df_vwap)} rows)")
    print(df_vwap["label"].value_counts(dropna=False).rename("VWAP label counts"))

    # Note: with only ~24 steps, you can't "hold out last 100".
    # For this horizon, a reasonable holdout is last 5 steps.
    holdout = min(5, len(df_twap) // 3)
    if len(df_twap) > holdout:
        print(f"\nSuggested split for this 2-hour horizon: last {holdout} steps as test.")
        print(f"Train={len(df_twap)-holdout}, Test={holdout}")


if __name__ == "__main__":
    main()