"""
run-dnn.py — JAX/Flax DNN trained separately on bc_vwap_*.csv and bc_twap_*.csv.

TWAP and VWAP are fundamentally different execution strategies, so a separate
model is trained for each.  Within each strategy, all matching CSVs are
concatenated (preserving row order, expected ~700 rows per strategy) and
split chronologically:
  - Train : first (1 - HOLDOUT_FRAC) fraction of rows
  - Test  : last  HOLDOUT_FRAC fraction of rows

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  KEY USER CONTROLS (edit these):
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  HOLDOUT_FRAC  -- fraction of rows held out for testing (chronological).
                   e.g. 0.20 -> last 20% of rows are the test set.
                   Set to 0.0 to train on all rows (no separate test set).

  CSV_DIR       -- folder to scan for CSVs (default: same dir as this script).
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Usage (from the repo root):
    uv run python "Part 3 Manny/run-dnn.py"
"""

from __future__ import annotations

import os
import glob
import warnings
import numpy as np
import pandas as pd

import jax
import jax.numpy as jnp
from flax import linen as nn
from flax.training import train_state
import optax

warnings.filterwarnings("ignore")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USER CONTROLS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Directory that contains the bc_*.csv files (default: same folder as this script)
CSV_DIR = os.path.dirname(os.path.abspath(__file__))

# Fraction of rows to hold out as a chronological test set (per strategy).
# e.g. 0.20 -> last 20% of the combined rows for that strategy are held out.
# Set to 0.0 to train and evaluate on all rows (no held-out split).
HOLDOUT_FRAC: float = 0.20

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MODEL / TRAINING HYPER-PARAMETERS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

HIDDEN_SIZE   = 64
DROPOUT_RATE  = 0.1
LEARNING_RATE = 1e-3
EPOCHS        = 300
BATCH_SIZE    = 64    # suits ~700-row datasets; lower (e.g. 16) for tiny CSVs
SEED          = 42
NUM_CLASSES   = 2   # 0 = HOLD, 1 = BUY

# BUY class-weight scaling factor.
# 0.0 = no up-weighting (model will likely ignore BUY)
# 1.0 = full inverse-frequency weight (~4x for 80/20 split)
# A value between those two interpolates, e.g. 0.5 = half-strength penalty.
BUY_WEIGHT_SCALE: float = 0.5

FEATURE_COLS = {
    # TWAP is purely time-paced: only time progress and inventory matter.
    "twap": [
        "time_frac",
        "time_remaining_pct",
        "remaining_qty",
        "remaining_frac",
    ],
    # VWAP is volume-paced: all market features are relevant.
    "vwap": [
        "time_frac",
        "time_remaining_pct",
        "remaining_qty",
        "remaining_frac",
        "market_volume",
        "volume_frac",
        "bid",
        "ask",
        "mid",
        "spread",
        "imbalance",
        "mid_ret",
    ],
}
LABEL_COL = "label"

# Strategies to run (script trains one model per entry)
STRATEGIES = ["vwap", "twap"]


# ─────────────────────────────────────────────────────────────────────────────
# Model
# ─────────────────────────────────────────────────────────────────────────────

class SimpleDNN(nn.Module):
    """3-hidden-layer MLP with LayerNorm + Dropout."""
    hidden_size:  int   = HIDDEN_SIZE
    dropout_rate: float = DROPOUT_RATE

    @nn.compact
    def __call__(self, x, train: bool = True):
        for _ in range(3):
            x = nn.Dense(self.hidden_size)(x)
            x = nn.LayerNorm()(x)
            x = nn.relu(x)
            x = nn.Dropout(self.dropout_rate)(x, deterministic=not train)
        x = nn.Dense(NUM_CLASSES)(x)
        return x


# ─────────────────────────────────────────────────────────────────────────────
# JAX helpers
# ─────────────────────────────────────────────────────────────────────────────

def cross_entropy(logits, labels, class_weights):
    """Weighted cross-entropy: up-weights rare classes (e.g. BUY) to fix
    the model collapsing to always predicting the majority class (HOLD)."""
    one_hot    = jax.nn.one_hot(labels, NUM_CLASSES)
    log_prob   = jax.nn.log_softmax(logits, axis=-1)
    # per-sample weight = weight of the true class
    weights    = jnp.sum(one_hot * class_weights, axis=-1)
    return -jnp.mean(weights * jnp.sum(one_hot * log_prob, axis=-1))


def accuracy(logits, labels):
    return jnp.mean(jnp.argmax(logits, axis=-1) == labels)


def create_state(n_features: int, rng: jax.Array) -> train_state.TrainState:
    model    = SimpleDNN()
    init_rng, drop_rng = jax.random.split(rng)
    sample_x = jnp.ones((1, n_features))
    params   = model.init({"params": init_rng, "dropout": drop_rng},
                           sample_x, train=True)
    tx = optax.adam(LEARNING_RATE)
    return train_state.TrainState.create(
        apply_fn=model.apply, params=params, tx=tx)


@jax.jit
def train_step(state, x, y, drop_rng, class_weights):
    def loss_fn(params):
        logits = state.apply_fn(params, x, train=True,
                                rngs={"dropout": drop_rng})
        return cross_entropy(logits, y, class_weights), logits
    (loss, logits), grads = jax.value_and_grad(loss_fn, has_aux=True)(state.params)
    state = state.apply_gradients(grads=grads)
    return state, loss, accuracy(logits, y)


@jax.jit
def eval_step(state, x, y, class_weights):
    logits = state.apply_fn(state.params, x, train=False)
    return cross_entropy(logits, y, class_weights), accuracy(logits, y)


def predict(state, X_np: np.ndarray) -> np.ndarray:
    logits = state.apply_fn(state.params,
                             jnp.asarray(X_np, dtype=jnp.float32),
                             train=False)
    return np.array(jnp.argmax(logits, axis=-1))


def make_batches(X, y, batch_size, rng_np):
    idx = rng_np.permutation(len(X))
    X, y = X[idx], y[idx]
    for s in range(0, len(X), batch_size):
        e = min(s + batch_size, len(X))
        yield X[s:e], y[s:e]


# ─────────────────────────────────────────────────────────────────────────────
# Data loading
# ─────────────────────────────────────────────────────────────────────────────

def load_strategy(csv_dir: str, strategy: str) -> tuple[np.ndarray, np.ndarray] | None:
    """
    Glob for bc_<strategy>_*.csv, concatenate in sorted order, return (X, y).
    Returns None if no files are found for this strategy.
    """
    paths = sorted(glob.glob(os.path.join(csv_dir, f"bc_{strategy}_*.csv")))
    if not paths:
        print(f"  [SKIP] No bc_{strategy}_*.csv files found in {csv_dir}")
        return None

    frames = []
    for path in paths:
        df = pd.read_csv(path)
        cols = FEATURE_COLS[strategy]
        missing = [c for c in cols + [LABEL_COL] if c not in df.columns]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        frames.append(df)
        print(f"  {os.path.basename(path)}  ->  {len(df)} rows  "
              f"(HOLD={int((df[LABEL_COL]==0).sum())}  BUY={int((df[LABEL_COL]==1).sum())})")

    combined = pd.concat(frames, ignore_index=True)
    print(f"  Combined: {len(combined)} rows  "
          f"HOLD={int((combined[LABEL_COL]==0).sum())}  "
          f"BUY={int((combined[LABEL_COL]==1).sum())}")

    cols = FEATURE_COLS[strategy]
    print(f"  Features ({len(cols)}): {cols}")
    X = combined[cols].values.astype(np.float32)
    y = combined[LABEL_COL].values.astype(np.int32)
    return X, y


def normalize(X_train: np.ndarray, X_test: np.ndarray):
    mu  = X_train.mean(axis=0)
    std = X_train.std(axis=0)
    std[std < 1e-8] = 1.0
    return (X_train - mu) / std, (X_test - mu) / std


# ─────────────────────────────────────────────────────────────────────────────
# Training loop
# ─────────────────────────────────────────────────────────────────────────────

def train_and_eval(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test:  np.ndarray,
    y_test:  np.ndarray,
    rng_key: jax.Array,
    has_test: bool,
) -> dict:
    state  = create_state(X_train.shape[1], rng_key)
    np_rng = np.random.default_rng(SEED)

    # Inverse-frequency class weights, scaled by BUY_WEIGHT_SCALE.
    # BUY_WEIGHT_SCALE=1.0 -> full inverse-freq (~4x for 80/20 split)
    # BUY_WEIGHT_SCALE=0.5 -> half-strength (~2x)
    # BUY_WEIGHT_SCALE=0.0 -> uniform weights (no correction)
    n_total = len(y_train)
    counts  = np.bincount(y_train, minlength=NUM_CLASSES).astype(np.float32)
    counts  = np.where(counts == 0, 1.0, counts)
    raw_w   = n_total / (NUM_CLASSES * counts)          # inverse-frequency
    weights = np.ones(NUM_CLASSES, dtype=np.float32)    # start from uniform
    weights[1] = 1.0 + (raw_w[1] - 1.0) * BUY_WEIGHT_SCALE  # blend toward raw
    class_weights = jnp.asarray(weights)
    print(f"  Class weights: HOLD={weights[0]:.3f}  BUY={weights[1]:.3f}  "
          f"(BUY_WEIGHT_SCALE={BUY_WEIGHT_SCALE})")

    header = (f"  {'Epoch':>6}  {'Train Loss':>11}  {'Train Acc':>10}"
              + (f"  {'Test Loss':>10}  {'Test Acc':>9}" if has_test else ""))
    print(header)
    print("  " + "-" * (55 if has_test else 30))

    for epoch in range(1, EPOCHS + 1):
        t_losses, t_accs = [], []
        rng_key, drop_key = jax.random.split(rng_key)

        for xb, yb in make_batches(X_train, y_train, BATCH_SIZE, np_rng):
            drop_key, dk = jax.random.split(drop_key)
            state, loss, acc = train_step(
                state,
                jnp.asarray(xb, dtype=jnp.float32),
                jnp.asarray(yb, dtype=jnp.int32),
                dk,
                class_weights,
            )
            t_losses.append(float(loss))
            t_accs.append(float(acc))

        if epoch % 50 == 0:
            row = (f"  {epoch:6d}  {np.mean(t_losses):11.4f}  "
                   f"{np.mean(t_accs):10.3f}")
            if has_test and len(X_test) > 0:
                vl, va = eval_step(
                    state,
                    jnp.asarray(X_test, dtype=jnp.float32),
                    jnp.asarray(y_test, dtype=jnp.int32),
                    class_weights,
                )
                row += f"  {float(vl):10.4f}  {float(va):9.3f}"
            print(row)

    preds = predict(state, X_test) if has_test and len(X_test) > 0 else np.array([])
    acc   = float(np.mean(preds == y_test)) if (has_test and len(y_test) > 0) else float("nan")
    return {"preds": preds, "y_true": y_test, "acc": acc}


def class_report(y_true: np.ndarray, y_pred: np.ndarray):
    print(f"\n  {'Class':6}  {'Precision':>10}  {'Recall':>8}  "
          f"{'TP':>5}  {'FP':>5}  {'FN':>5}")
    print("  " + "-" * 50)
    for cls, name in [(0, "HOLD"), (1, "BUY")]:
        tp = int(np.sum((y_pred == cls) & (y_true == cls)))
        fp = int(np.sum((y_pred == cls) & (y_true != cls)))
        fn = int(np.sum((y_pred != cls) & (y_true == cls)))
        prec = tp / (tp + fp) if (tp + fp) > 0 else float("nan")
        rec  = tp / (tp + fn) if (tp + fn) > 0 else float("nan")
        print(f"  {name:6}  {prec:10.3f}  {rec:8.3f}  "
              f"{tp:5d}  {fp:5d}  {fn:5d}")


# ─────────────────────────────────────────────────────────────────────────────
# Per-strategy pipeline
# ─────────────────────────────────────────────────────────────────────────────

def run_strategy(strategy: str, rng_key: jax.Array) -> dict | None:
    print(f"\n{'#'*60}")
    print(f"  Strategy : {strategy.upper()}")
    print(f"{'#'*60}")

    data = load_strategy(CSV_DIR, strategy)
    if data is None:
        return None
    X, y = data
    n = len(X)

    if HOLDOUT_FRAC <= 0.0 or n < 2:
        print(f"\n  HOLDOUT_FRAC={HOLDOUT_FRAC} -> no held-out split; train == test.")
        mu  = X.mean(axis=0)
        std = X.std(axis=0);  std[std < 1e-8] = 1.0
        X_n = (X - mu) / std
        X_tr, y_tr = X_n, y
        X_te, y_te = X_n, y
        has_test   = True
        split_row  = 0
    else:
        split_row = max(1, int(round(n * (1.0 - HOLDOUT_FRAC))))
        print(f"\n  Chronological split  (HOLDOUT_FRAC={HOLDOUT_FRAC})")
        print(f"  Train: rows 0..{split_row-1}  ({split_row} rows)  "
              f"HOLD={int(np.sum(y[:split_row]==0))}  BUY={int(np.sum(y[:split_row]==1))}")
        print(f"  Test : rows {split_row}..{n-1}  ({n-split_row} rows)  "
              f"HOLD={int(np.sum(y[split_row:]==0))}  BUY={int(np.sum(y[split_row:]==1))}")

        X_tr_raw, y_tr = X[:split_row], y[:split_row]
        X_te_raw, y_te = X[split_row:], y[split_row:]
        X_tr, X_te = normalize(X_tr_raw, X_te_raw)
        has_test   = True

    print(f"\n  Training ({EPOCHS} epochs, hidden={HIDDEN_SIZE}, lr={LEARNING_RATE}) ...")
    res = train_and_eval(X_tr, y_tr, X_te, y_te, rng_key, has_test=has_test)

    print(f"\n  --- {strategy.upper()} Results ---")
    if has_test and len(res["y_true"]) > 0:
        n_correct = int(np.sum(res["preds"] == res["y_true"]))
        print(f"  Test accuracy : {res['acc']:.3f}  ({n_correct}/{len(res['y_true'])})")
        print(f"  True labels   : {res['y_true'].tolist()}")
        print(f"  Predictions   : {res['preds'].tolist()}")
        class_report(res["y_true"], res["preds"])

    return {"strategy": strategy, "acc": res["acc"]}


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  JAX DNN -- VWAP / TWAP Behavior Cloning (separate models)")
    print("=" * 60)
    print(f"\n  JAX backend : {jax.default_backend()}")
    print(f"  JAX devices : {jax.devices()}")
    print(f"  CSV dir     : {CSV_DIR}")

    rng = jax.random.PRNGKey(SEED)
    results = []

    for strategy in STRATEGIES:
        rng, sub = jax.random.split(rng)
        r = run_strategy(strategy, sub)
        if r is not None:
            results.append(r)

    if results:
        print("\n" + "=" * 60)
        print("  SUMMARY")
        print("=" * 60)
        print(f"  {'Strategy':8}  {'Test Accuracy':>14}")
        print("  " + "-" * 25)
        for r in results:
            print(f"  {r['strategy'].upper():8}  {r['acc']:14.3f}")
        print("=" * 60)


if __name__ == "__main__":
    main()
