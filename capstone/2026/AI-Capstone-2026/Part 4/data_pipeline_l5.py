"""
data_pipeline_l5.py — Build behavior-cloning datasets from AAPL LOBSTER L5 data.

Loads all AAPL days from Datasets/AAPL_LOBSTER_L5/data/, engineers L5 features,
generates expert VWAP/TWAP labels using BaselineAgent, and constructs overlapping
sequences for RNN training.

Usage:
    uv run python "Part 4/data_pipeline_l5.py"                 # full run
    uv run python "Part 4/data_pipeline_l5.py" --dry-run       # single-day smoke test
    uv run python "Part 4/data_pipeline_l5.py" --strategy time  # TWAP labels
"""

from __future__ import annotations

import argparse
import glob
import importlib.util
import os
import sys
from dataclasses import dataclass, field
from typing import List, Tuple

import numpy as np
import pandas as pd

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SCALE_PRICE = 10_000.0

# LOBSTER L5 orderbook columns (20 total, no header):
#   Ask_Price_1, Ask_Size_1, Bid_Price_1, Bid_Size_1,
#   Ask_Price_2, Ask_Size_2, Bid_Price_2, Bid_Size_2,
#   ...
#   Ask_Price_5, Ask_Size_5, Bid_Price_5, Bid_Size_5

OB_COLS = []
for lvl in range(1, 6):
    OB_COLS.extend([
        f"Ask_Price_{lvl}", f"Ask_Size_{lvl}",
        f"Bid_Price_{lvl}", f"Bid_Size_{lvl}",
    ])

MSG_COLS = ["Time", "Type", "OrderID", "Size", "Price", "Direction"]

PROJ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJ_ROOT, "Datasets", "data")
BASELINE_AGENT_PY = os.path.join(PROJ_ROOT, "Part 3", "baseline_agent.py")

# Days to use for testing (held out of training).  Everything else → train.
TEST_DAYS = [
    "2021-07-13",  # Recent-ish day, different market regime
    "2019-03-27",  # High-activity day (largest file)
]


@dataclass
class PipelineCfg:
    """Pipeline configuration."""
    strategy: str = "volume"          # "volume" (VWAP) or "time" (TWAP)
    horizon_secs: int = 30 * 60       # 30 minutes
    step_secs: int = 10               # 10-second decision interval
    total_qty: int = 1_200
    batch_size: int = 100
    direction: str = "buy"
    seq_len: int = 64                 # RNN sequence length
    stride: int = 1                   # sequence stride (overlap)
    use_limit_orders: bool = False
    aggression_factor: float = 1.0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Dynamic import of BaselineAgent
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _load_baseline_agent_class(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(f"baseline_agent.py not found: {path}")
    spec = importlib.util.spec_from_file_location("baseline_agent", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.BaselineAgent


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LOBSTER L5 Loading
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def discover_days(data_dir: str) -> List[str]:
    """Find all AAPL days available in the dataset, return sorted date strings."""
    pattern = os.path.join(data_dir, "Book_5", "AAPL_*_orderbook_5.csv")
    paths = sorted(glob.glob(pattern))
    dates = []
    for p in paths:
        base = os.path.basename(p)
        # AAPL_2019-01-30_34200000_57600000_orderbook_5.csv
        parts = base.split("_")
        if len(parts) >= 2:
            dates.append(parts[1])
    return dates


def load_lobster_l5_day(data_dir: str, date_str: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load one day of LOBSTER L5 data (messages + orderbook)."""
    ob_pattern = os.path.join(data_dir, "Book_5", f"AAPL_{date_str}_*_orderbook_5.csv")
    msg_pattern = os.path.join(data_dir, "Flow_5", f"AAPL_{date_str}_*_message_5.csv")

    ob_files = glob.glob(ob_pattern)
    msg_files = glob.glob(msg_pattern)
    if not ob_files or not msg_files:
        raise FileNotFoundError(f"No L5 files for date {date_str}")

    orderbook = pd.read_csv(ob_files[0], header=None, names=OB_COLS)
    messages = pd.read_csv(msg_files[0], header=None, names=MSG_COLS)

    # Scale prices from integer units to dollars
    price_cols = [c for c in OB_COLS if "Price" in c]
    for c in price_cols:
        orderbook[c] = orderbook[c] / SCALE_PRICE
    messages["Price"] = messages["Price"] / SCALE_PRICE

    # Align lengths
    n = min(len(messages), len(orderbook))
    messages = messages.iloc[:n].reset_index(drop=True)
    orderbook = orderbook.iloc[:n].reset_index(drop=True)

    return messages, orderbook


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Feature Engineering
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def engineer_episode_features(
    messages: pd.DataFrame,
    orderbook: pd.DataFrame,
    cfg: PipelineCfg,
    BaselineAgent,
) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """
    Build a single episode's feature matrix and label vector.

    Returns
    -------
    features : np.ndarray, shape (T, n_features)
    labels   : np.ndarray, shape (T,), int32, values in {0, 1}
    col_names: list of feature names
    """
    t0 = float(messages["Time"].iloc[0])
    t_end = t0 + float(cfg.horizon_secs)

    mask = messages["Time"] <= t_end
    msg = messages.loc[mask].reset_index(drop=True)
    ob = orderbook.loc[mask].reset_index(drop=True)

    if len(msg) < 10:
        raise ValueError("Not enough data in the horizon slice.")

    # Cumulative trade volume
    trade_mask = msg["Type"].isin([4, 5])
    trade_sizes = msg["Size"].where(trade_mask, 0).astype(np.int64)
    cum_volume = trade_sizes.cumsum().to_numpy(dtype=np.int64)
    final_vol = max(int(cum_volume[-1]), 1)

    # Decision times (every step_secs, excluding t=0)
    decision_offsets = np.arange(cfg.step_secs, cfg.horizon_secs + 1, cfg.step_secs, dtype=np.int64)
    decision_times = t0 + decision_offsets
    total_steps = len(decision_times)

    # Initialize baseline agent for label generation
    agent = BaselineAgent(
        strategy=cfg.strategy,
        total_qty=cfg.total_qty,
        batch_size=cfg.batch_size,
        total_steps=total_steps,
        use_limit_orders=cfg.use_limit_orders,
        aggression_factor=cfg.aggression_factor,
        verbose=False,
        total_market_volume=final_vol if cfg.strategy == "volume" else 0,
    )
    agent.reset()

    times = msg["Time"].to_numpy(dtype=np.float64)
    remaining_qty = cfg.total_qty
    mid_prev = None

    feature_rows = []
    label_list = []

    for k, t_dec in enumerate(decision_times):
        idx = int(np.searchsorted(times, t_dec, side="right") - 1)
        if idx < 0:
            continue

        row = ob.iloc[idx]

        # --- Raw L5 book features (20) ---
        bid_prices = [float(row[f"Bid_Price_{lvl}"]) for lvl in range(1, 6)]
        bid_sizes = [float(row[f"Bid_Size_{lvl}"]) for lvl in range(1, 6)]
        ask_prices = [float(row[f"Ask_Price_{lvl}"]) for lvl in range(1, 6)]
        ask_sizes = [float(row[f"Ask_Size_{lvl}"]) for lvl in range(1, 6)]

        if bid_prices[0] <= 0 or ask_prices[0] <= 0:
            continue

        # --- Engineered features ---
        mid = (bid_prices[0] + ask_prices[0]) / 2.0
        spread = ask_prices[0] - bid_prices[0]

        # Microprice: size-weighted midprice
        total_l1 = bid_sizes[0] + ask_sizes[0]
        microprice = (bid_prices[0] * ask_sizes[0] + ask_prices[0] * bid_sizes[0]) / max(total_l1, 1e-9)

        # L1 imbalance
        l1_imbal = (bid_sizes[0] - ask_sizes[0]) / max(bid_sizes[0] + ask_sizes[0], 1e-9)

        # Aggregate imbalance across L2-L5
        total_bid_depth = sum(bid_sizes)
        total_ask_depth = sum(ask_sizes)
        deep_imbal = (total_bid_depth - total_ask_depth) / max(total_bid_depth + total_ask_depth, 1e-9)

        # Log mid return
        mid_ret = 0.0 if (mid_prev is None or mid_prev <= 0) else float(np.log(max(mid, 1e-9) / mid_prev))

        # Volume features
        market_volume = int(cum_volume[idx])
        volume_frac = market_volume / float(final_vol)

        # --- Execution-state features ---
        time_frac = (k + 1) / float(total_steps)
        time_remaining_pct = 1.0 - time_frac
        remaining_frac = remaining_qty / float(cfg.total_qty)
        remaining_qty_norm = remaining_qty / float(cfg.total_qty)

        # --- Get expert label ---
        action, _ = agent.get_action(
            features={},
            remaining_qty=remaining_qty,
            time_remaining_pct=time_remaining_pct,
            direction=cfg.direction,
            market_volume=market_volume,
        )
        label = 1 if action in (1, 3) else 0  # BUY or HOLD

        # Build feature vector
        feats = (
            bid_prices + bid_sizes + ask_prices + ask_sizes +  # 20 raw
            [mid, microprice, spread, l1_imbal, deep_imbal,    # 5 engineered
             total_bid_depth, total_ask_depth, mid_ret,        # 3 more
             volume_frac,                                       # 1
             time_frac, time_remaining_pct,                    # 2 execution-state
             remaining_qty_norm, remaining_frac]               # 2
        )
        feature_rows.append(feats)
        label_list.append(label)

        # Update execution state
        if label == 1 and remaining_qty > 0:
            remaining_qty = max(0, remaining_qty - cfg.batch_size)
        mid_prev = mid

        if remaining_qty == 0:
            # Fill remaining steps with HOLD after completion
            for kk in range(k + 1, total_steps):
                t_dec2 = decision_times[kk]
                idx2 = int(np.searchsorted(times, t_dec2, side="right") - 1)
                if idx2 < 0:
                    continue
                row2 = ob.iloc[idx2]
                bp2 = [float(row2[f"Bid_Price_{l}"]) for l in range(1, 6)]
                bs2 = [float(row2[f"Bid_Size_{l}"]) for l in range(1, 6)]
                ap2 = [float(row2[f"Ask_Price_{l}"]) for l in range(1, 6)]
                as2 = [float(row2[f"Ask_Size_{l}"]) for l in range(1, 6)]
                if bp2[0] <= 0 or ap2[0] <= 0:
                    continue
                mid2 = (bp2[0] + ap2[0]) / 2.0
                spread2 = ap2[0] - bp2[0]
                tl2 = bs2[0] + as2[0]
                micro2 = (bp2[0] * as2[0] + ap2[0] * bs2[0]) / max(tl2, 1e-9)
                l1i2 = (bs2[0] - as2[0]) / max(bs2[0] + as2[0], 1e-9)
                tbd2 = sum(bs2)
                tad2 = sum(as2)
                di2 = (tbd2 - tad2) / max(tbd2 + tad2, 1e-9)
                mr2 = 0.0 if mid_prev is None or mid_prev <= 0 else float(np.log(max(mid2, 1e-9) / mid_prev))
                mv2 = int(cum_volume[idx2])
                vf2 = mv2 / float(final_vol)
                tf2 = (kk + 1) / float(total_steps)
                trp2 = 1.0 - tf2
                f2 = (
                    bp2 + bs2 + ap2 + as2 +
                    [mid2, micro2, spread2, l1i2, di2,
                     tbd2, tad2, mr2, vf2,
                     tf2, trp2, 0.0, 0.0]
                )
                feature_rows.append(f2)
                label_list.append(0)
                mid_prev = mid2
            break

    features = np.array(feature_rows, dtype=np.float32)
    labels = np.array(label_list, dtype=np.int32)

    col_names = (
        [f"bid_price_{l}" for l in range(1, 6)]
        + [f"bid_size_{l}" for l in range(1, 6)]
        + [f"ask_price_{l}" for l in range(1, 6)]
        + [f"ask_size_{l}" for l in range(1, 6)]
        + ["mid", "microprice", "spread", "l1_imbalance", "deep_imbalance",
           "total_bid_depth", "total_ask_depth", "mid_return", "volume_frac",
           "time_frac", "time_remaining_pct", "remaining_qty_norm", "remaining_frac"]
    )
    return features, labels, col_names


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Sequence Construction
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_sequences(
    features: np.ndarray,
    labels: np.ndarray,
    seq_len: int,
    stride: int = 1,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Build overlapping sequences from a single episode.

    Parameters
    ----------
    features : (T, F)
    labels   : (T,)
    seq_len  : window length
    stride   : step between windows

    Returns
    -------
    X : (N, seq_len, F)
    y : (N, seq_len)   — per-timestep labels
    """
    T = len(features)
    if T < seq_len:
        # Pad with zeros at the beginning
        pad_len = seq_len - T
        features = np.vstack([np.zeros((pad_len, features.shape[1]), dtype=features.dtype), features])
        labels = np.concatenate([np.zeros(pad_len, dtype=labels.dtype), labels])
        T = seq_len

    seqs_X, seqs_y = [], []
    for start in range(0, T - seq_len + 1, stride):
        seqs_X.append(features[start : start + seq_len])
        seqs_y.append(labels[start : start + seq_len])

    return np.array(seqs_X, dtype=np.float32), np.array(seqs_y, dtype=np.int32)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Normalization
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def normalize_sequences(
    X_train: np.ndarray,
    X_test: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Z-score normalization computed on training data.
    Returns (X_train_norm, X_test_norm, mu, std).
    """
    # Compute stats over (N, T) → per-feature
    flat = X_train.reshape(-1, X_train.shape[-1])
    mu = flat.mean(axis=0)
    std = flat.std(axis=0)
    std[std < 1e-8] = 1.0

    X_train_norm = (X_train - mu) / std
    X_test_norm = (X_test - mu) / std
    return X_train_norm, X_test_norm, mu, std


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Full Pipeline
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_dataset(
    cfg: PipelineCfg,
    data_dir: str = DATA_DIR,
    test_days: List[str] = TEST_DAYS,
    max_days: int | None = None,
    verbose: bool = True,
) -> dict:
    """
    Full pipeline: load all days → engineer features → generate labels
    → build sequences → split by day → normalize.

    Returns dict with keys:
        X_train, y_train, X_test, y_test  (numpy arrays)
        feature_names, train_days, test_days
        mu, std  (normalization stats)
    """
    BaselineAgent = _load_baseline_agent_class(BASELINE_AGENT_PY)
    all_dates = discover_days(data_dir)

    if max_days is not None:
        all_dates = all_dates[:max_days]

    if verbose:
        print(f"  Found {len(all_dates)} AAPL days: {all_dates}")
        print(f"  Strategy: {cfg.strategy.upper()}")
        print(f"  Seq len: {cfg.seq_len}, Stride: {cfg.stride}")

    train_seqs_X, train_seqs_y = [], []
    test_seqs_X, test_seqs_y = [], []
    actual_train_days, actual_test_days = [], []
    col_names = []

    for date_str in all_dates:
        if verbose:
            print(f"\n  Processing {date_str} ...", end=" ")

        try:
            messages, orderbook = load_lobster_l5_day(data_dir, date_str)
        except Exception as e:
            print(f"SKIP ({e})")
            continue

        try:
            feats, labels, col_names = engineer_episode_features(
                messages, orderbook, cfg, BaselineAgent
            )
        except Exception as e:
            print(f"SKIP ({e})")
            continue

        X_seqs, y_seqs = build_sequences(feats, labels, cfg.seq_len, cfg.stride)

        n_buy = int(labels.sum())
        n_hold = len(labels) - n_buy
        if verbose:
            print(f"{len(feats)} steps, {len(X_seqs)} seqs, HOLD={n_hold} BUY={n_buy}")

        is_test = any(td in date_str for td in test_days)
        if is_test:
            test_seqs_X.append(X_seqs)
            test_seqs_y.append(y_seqs)
            actual_test_days.append(date_str)
        else:
            train_seqs_X.append(X_seqs)
            train_seqs_y.append(y_seqs)
            actual_train_days.append(date_str)

    X_train = np.concatenate(train_seqs_X, axis=0) if train_seqs_X else np.empty((0, cfg.seq_len, 0))
    y_train = np.concatenate(train_seqs_y, axis=0) if train_seqs_y else np.empty((0, cfg.seq_len), dtype=np.int32)
    X_test = np.concatenate(test_seqs_X, axis=0) if test_seqs_X else np.empty((0, cfg.seq_len, 0))
    y_test = np.concatenate(test_seqs_y, axis=0) if test_seqs_y else np.empty((0, cfg.seq_len), dtype=np.int32)

    # Normalize
    if len(X_train) > 0 and X_train.shape[-1] > 0:
        if len(X_test) > 0 and X_test.shape[-1] > 0:
            X_train, X_test, mu, std = normalize_sequences(X_train, X_test)
        else:
            flat = X_train.reshape(-1, X_train.shape[-1])
            mu = flat.mean(axis=0)
            std = flat.std(axis=0)
            std[std < 1e-8] = 1.0
            X_train = (X_train - mu) / std
    else:
        mu, std = np.zeros(1), np.ones(1)

    if verbose:
        print(f"\n  ═══ Dataset Summary ═══")
        print(f"  Train: {X_train.shape[0]} sequences from {len(actual_train_days)} days")
        print(f"  Test:  {X_test.shape[0]} sequences from {len(actual_test_days)} days")
        print(f"  Shape: X=({X_train.shape}), y=({y_train.shape})")
        print(f"  Features: {len(col_names)}")
        total_train_labels = y_train.flatten()
        total_test_labels = y_test.flatten()
        print(f"  Train labels: HOLD={int((total_train_labels==0).sum())} BUY={int((total_train_labels==1).sum())}")
        print(f"  Test labels:  HOLD={int((total_test_labels==0).sum())} BUY={int((total_test_labels==1).sum())}")

    return {
        "X_train": X_train,
        "y_train": y_train,
        "X_test": X_test,
        "y_test": y_test,
        "feature_names": col_names,
        "train_days": actual_train_days,
        "test_days": actual_test_days,
        "mu": mu,
        "std": std,
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CLI
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def main():
    parser = argparse.ArgumentParser(description="Build BC dataset from AAPL LOBSTER L5")
    parser.add_argument("--strategy", default="volume", choices=["volume", "time"])
    parser.add_argument("--seq-len", type=int, default=64)
    parser.add_argument("--stride", type=int, default=1)
    parser.add_argument("--dry-run", action="store_true", help="Load only 1 day")
    args = parser.parse_args()

    cfg = PipelineCfg(strategy=args.strategy, seq_len=args.seq_len, stride=args.stride)

    print("=" * 60)
    print("  AAPL LOBSTER L5 — Behavior Cloning Data Pipeline")
    print("=" * 60)

    data = build_dataset(
        cfg,
        max_days=1 if args.dry_run else None,
        test_days=[] if args.dry_run else TEST_DAYS,
    )

    print(f"\n  Feature names: {data['feature_names']}")
    print("\n  ✓ Pipeline complete.")


if __name__ == "__main__":
    main()
