"""
train_rnn_bc.py — Supervised behavior cloning with GRU-RNN on AAPL LOBSTER L5.

Trains an ActorRNN (or variant) to predict VWAP/TWAP expert actions from
sequential order book features.  Supports hyperparameter sweeps and produces
detailed experiment logs.

Usage:
    # Quick smoke test (3 epochs, 1 day)
    uv run python "Part 4/train_rnn_bc.py" --epochs 3 --days 1

    # Default training
    uv run python "Part 4/train_rnn_bc.py"

    # Custom experiment
    uv run python "Part 4/train_rnn_bc.py" --arch gru --hidden-dim 128 --lr 3e-4 --epochs 100

    # Full sweep
    uv run python "Part 4/train_rnn_bc.py" --sweep
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Tuple

import numpy as np

import jax
import jax.numpy as jnp
from flax import nnx
import optax

try:
    import wandb
    HAS_WANDB = True
except ImportError:
    HAS_WANDB = False

# Local imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data_pipeline_l5 import PipelineCfg, build_dataset
from models import create_model, MODEL_REGISTRY

PROJ_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Training Configuration
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class TrainCfg:
    # Architecture
    arch: str = "gru"
    hidden_dim: int = 128
    fc_dim: int = 128
    dropout_rate: float = 0.1

    # Data
    strategy: str = "volume"
    seq_len: int = 64
    stride: int = 1

    # Training
    epochs: int = 100
    batch_size: int = 32
    lr: float = 3e-4
    max_grad_norm: float = 1.0
    buy_weight_scale: float = 0.5
    seed: int = 42

    # Misc
    log_every: int = 10
    num_classes: int = 2
    max_days: int | None = None  # None = all days

    # Wandb
    use_wandb: bool = False
    wandb_project: str = "capstone-rnn-bc"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Metrics
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def compute_metrics(logits: jax.Array, labels: jax.Array) -> Dict[str, float]:
    """Compute accuracy, precision, recall, F1 for BUY class."""
    preds = jnp.argmax(logits, axis=-1).flatten()
    truth = labels.flatten()

    acc = float(jnp.mean(preds == truth))

    # BUY class (1) metrics
    tp = float(jnp.sum((preds == 1) & (truth == 1)))
    fp = float(jnp.sum((preds == 1) & (truth == 0)))
    fn = float(jnp.sum((preds == 0) & (truth == 1)))

    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0

    return {"acc": acc, "precision": prec, "recall": rec, "f1": f1,
            "tp": tp, "fp": fp, "fn": fn}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Loss
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def weighted_cross_entropy(
    logits: jax.Array,
    labels: jax.Array,
    class_weights: jax.Array,
) -> jax.Array:
    """
    Weighted cross-entropy loss (same approach as Part 3).
    logits: (B, T, C), labels: (B, T), class_weights: (C,)
    """
    num_classes = logits.shape[-1]
    one_hot = jax.nn.one_hot(labels, num_classes)       # (B, T, C)
    log_prob = jax.nn.log_softmax(logits, axis=-1)      # (B, T, C)
    weights = jnp.sum(one_hot * class_weights, axis=-1)  # (B, T)
    loss = -jnp.mean(weights * jnp.sum(one_hot * log_prob, axis=-1))
    return loss


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Batching
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def make_batches(X: np.ndarray, y: np.ndarray, batch_size: int, rng: np.random.Generator):
    """Yield shuffled mini-batches."""
    n = len(X)
    idx = rng.permutation(n)
    X, y = X[idx], y[idx]
    for s in range(0, n, batch_size):
        e = min(s + batch_size, n)
        yield (jnp.asarray(X[s:e], dtype=jnp.float32),
               jnp.asarray(y[s:e], dtype=jnp.int32))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Training Loop
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def train_and_eval(
    cfg: TrainCfg,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    run_name: str = "",
) -> Dict[str, Any]:
    """
    Train the model and evaluate on test set.

    Returns dict with final metrics and training history.
    """
    n_features = X_train.shape[-1]

    # Create model
    model = create_model(
        arch=cfg.arch,
        n_features=n_features,
        num_classes=cfg.num_classes,
        fc_dim=cfg.fc_dim,
        hidden_dim=cfg.hidden_dim,
        dropout_rate=cfg.dropout_rate,
        seed=cfg.seed,
    )

    # Optimizer with gradient clipping
    tx = optax.chain(
        optax.clip_by_global_norm(cfg.max_grad_norm),
        optax.adam(cfg.lr),
    )
    optimizer = nnx.Optimizer(model, tx)

    # Class weights (inverse-frequency, scaled)
    flat_labels = y_train.flatten()
    counts = np.bincount(flat_labels, minlength=cfg.num_classes).astype(np.float32)
    counts = np.where(counts == 0, 1.0, counts)
    raw_w = len(flat_labels) / (cfg.num_classes * counts)
    weights = np.ones(cfg.num_classes, dtype=np.float32)
    weights[1] = 1.0 + (raw_w[1] - 1.0) * cfg.buy_weight_scale
    class_weights = jnp.asarray(weights)

    print(f"  Class weights: HOLD={weights[0]:.3f}  BUY={weights[1]:.3f}")
    print(f"  Train sequences: {len(X_train)}")
    print(f"  Test sequences:  {len(X_test)}")

    # Param count
    params = nnx.state(model, nnx.Param)
    n_params = sum(p.size for p in jax.tree.leaves(params))
    print(f"  Parameters: {n_params:,}")

    np_rng = np.random.default_rng(cfg.seed)

    # --- W&B init ---
    wb_run = None
    if cfg.use_wandb and HAS_WANDB:
        wb_run = wandb.init(
            project=cfg.wandb_project,
            name=run_name or f"{cfg.arch}_h{cfg.hidden_dim}",
            config={
                "arch": cfg.arch,
                "hidden_dim": cfg.hidden_dim,
                "fc_dim": cfg.fc_dim,
                "dropout_rate": cfg.dropout_rate,
                "strategy": cfg.strategy,
                "seq_len": cfg.seq_len,
                "stride": cfg.stride,
                "epochs": cfg.epochs,
                "batch_size": cfg.batch_size,
                "lr": cfg.lr,
                "max_grad_norm": cfg.max_grad_norm,
                "buy_weight_scale": cfg.buy_weight_scale,
                "seed": cfg.seed,
                "n_params": n_params,
                "train_sequences": len(X_train),
                "test_sequences": len(X_test),
                "class_weight_hold": float(weights[0]),
                "class_weight_buy": float(weights[1]),
            },
        )

    # Training history
    history = {
        "epoch": [], "train_loss": [], "train_acc": [],
        "test_loss": [], "test_acc": [], "test_precision": [],
        "test_recall": [], "test_f1": [],
    }

    best_f1 = -1.0
    best_epoch = 0

    # Define train step
    @nnx.jit
    def train_step(model, optimizer, xb, yb, cw):
        def loss_fn(model):
            logits = model(xb, train=True)
            return weighted_cross_entropy(logits, yb, cw)

        loss, grads = nnx.value_and_grad(loss_fn)(model)
        optimizer.update(grads)
        return loss

    @nnx.jit
    def eval_step(model, x, y, cw):
        logits = model(x, train=False)
        loss = weighted_cross_entropy(logits, y, cw)
        return logits, loss

    # Header
    print(f"\n  {'Ep':>5}  {'TrLoss':>8}  {'TrAcc':>7}  {'TeLoss':>8}  "
          f"{'TeAcc':>7}  {'Prec':>6}  {'Rec':>6}  {'F1':>6}")
    print("  " + "-" * 70)

    t_start = time.time()

    for epoch in range(1, cfg.epochs + 1):
        # --- Train ---
        epoch_losses = []
        for xb, yb in make_batches(X_train, y_train, cfg.batch_size, np_rng):
            loss = train_step(model, optimizer, xb, yb, class_weights)
            epoch_losses.append(float(loss))

        train_loss = np.mean(epoch_losses)

        has_test = len(X_test) > 0

        # Train accuracy (compute on full train set for logging, but only periodically)
        if epoch % cfg.log_every == 0 or epoch == 1 or epoch == cfg.epochs:
            if len(X_train) > 512:
                all_train_logits = []
                for i in range(0, len(X_train), 512):
                    chunk_x = jnp.asarray(X_train[i:i+512], dtype=jnp.float32)
                    chunk_y = jnp.asarray(y_train[i:i+512], dtype=jnp.int32)
                    tl, _ = eval_step(model, chunk_x, chunk_y, class_weights)
                    all_train_logits.append(tl)
                train_logits = jnp.concatenate(all_train_logits, axis=0)
            else:
                train_logits, _ = eval_step(
                    model,
                    jnp.asarray(X_train, dtype=jnp.float32),
                    jnp.asarray(y_train, dtype=jnp.int32),
                    class_weights,
                )
            train_metrics = compute_metrics(train_logits, jnp.asarray(y_train, dtype=jnp.int32))

            # Test evaluation
            if has_test:
                if len(X_test) > 512:
                    all_logits = []
                    all_losses = []
                    for i in range(0, len(X_test), 512):
                        chunk_x = jnp.asarray(X_test[i:i+512], dtype=jnp.float32)
                        chunk_y = jnp.asarray(y_test[i:i+512], dtype=jnp.int32)
                        logits_chunk, loss_chunk = eval_step(model, chunk_x, chunk_y, class_weights)
                        all_logits.append(logits_chunk)
                        all_losses.append(float(loss_chunk))
                    test_logits = jnp.concatenate(all_logits, axis=0)
                    test_loss = np.mean(all_losses)
                else:
                    test_logits, test_loss = eval_step(
                        model,
                        jnp.asarray(X_test, dtype=jnp.float32),
                        jnp.asarray(y_test, dtype=jnp.int32),
                        class_weights,
                    )
                    test_loss = float(test_loss)
                test_metrics = compute_metrics(test_logits, jnp.asarray(y_test, dtype=jnp.int32))
            else:
                # No test set — use train metrics as a proxy
                test_loss = train_loss
                test_metrics = train_metrics

            print(f"  {epoch:5d}  {train_loss:8.4f}  {train_metrics['acc']:7.4f}  "
                  f"{test_loss:8.4f}  {test_metrics['acc']:7.4f}  "
                  f"{test_metrics['precision']:6.3f}  {test_metrics['recall']:6.3f}  "
                  f"{test_metrics['f1']:6.3f}")

            # History
            history["epoch"].append(epoch)
            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_metrics["acc"])
            history["test_loss"].append(test_loss)
            history["test_acc"].append(test_metrics["acc"])
            history["test_precision"].append(test_metrics["precision"])
            history["test_recall"].append(test_metrics["recall"])
            history["test_f1"].append(test_metrics["f1"])

            # --- W&B per-epoch logging ---
            if wb_run is not None:
                wb_run.log({
                    "epoch": epoch,
                    "train/loss": train_loss,
                    "train/acc": train_metrics["acc"],
                    "test/loss": test_loss,
                    "test/acc": test_metrics["acc"],
                    "test/precision": test_metrics["precision"],
                    "test/recall": test_metrics["recall"],
                    "test/f1": test_metrics["f1"],
                })

            if test_metrics["f1"] > best_f1:
                best_f1 = test_metrics["f1"]
                best_epoch = epoch

    elapsed = time.time() - t_start

    print(f"\n  Training complete in {elapsed:.1f}s")
    print(f"  Best test F1: {best_f1:.4f} (epoch {best_epoch})")

    result = {
        "best_f1": best_f1,
        "best_epoch": best_epoch,
        "final_test_acc": history["test_acc"][-1] if history["test_acc"] else 0.0,
        "final_test_f1": history["test_f1"][-1] if history["test_f1"] else 0.0,
        "final_test_precision": history["test_precision"][-1] if history["test_precision"] else 0.0,
        "final_test_recall": history["test_recall"][-1] if history["test_recall"] else 0.0,
        "elapsed_s": elapsed,
        "n_params": n_params,
        "history": history,
        "cfg": cfg,
    }

    # --- W&B final summary ---
    if wb_run is not None:
        wb_run.summary["best_f1"] = best_f1
        wb_run.summary["best_epoch"] = best_epoch
        wb_run.summary["elapsed_s"] = elapsed
        wb_run.finish()

    return result


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Experiment Logging
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def append_experiment_log(
    run_id: int,
    name: str,
    cfg: TrainCfg,
    result: Dict[str, Any],
    train_days: List[str],
    test_days: List[str],
    notes: str = "",
):
    """Append a row to Part 4/experiment_log.md."""
    log_path = os.path.join(PROJ_ROOT, "Part 4", "experiment_log.md")

    # Create header if file doesn't exist
    if not os.path.exists(log_path):
        header = """# Experiment Log — Part 4: RNN Behavior Cloning (AAPL LOBSTER L5)

## Column Definitions

| Column | Description |
|--------|-------------|
| `run_id` | Experiment ID |
| `name` | Short experiment name |
| `date` | Date (YYYY-MM-DD) |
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

| run_id | name | date | strategy | arch | hidden_dim | fc_dim | seq_len | lr | epochs | batch_size | buy_wt | dropout | n_params | train_days | test_days | test_acc | test_prec | test_rec | test_f1 | best_f1 | best_ep | time_s | notes |
|--------|------|------|----------|------|------------|--------|---------|-----|--------|------------|--------|---------|----------|------------|-----------|----------|-----------|----------|---------|---------|---------|--------|-------|
"""
        with open(log_path, "w") as f:
            f.write(header)

    # Append row
    row = (
        f"| {run_id} "
        f"| {name} "
        f"| {datetime.now().strftime('%Y-%m-%d')} "
        f"| {cfg.strategy} "
        f"| {cfg.arch} "
        f"| {cfg.hidden_dim} "
        f"| {cfg.fc_dim} "
        f"| {cfg.seq_len} "
        f"| {cfg.lr} "
        f"| {cfg.epochs} "
        f"| {cfg.batch_size} "
        f"| {cfg.buy_weight_scale} "
        f"| {cfg.dropout_rate} "
        f"| {result['n_params']:,} "
        f"| {len(train_days)} "
        f"| {len(test_days)} "
        f"| {result['final_test_acc']:.4f} "
        f"| {result['final_test_precision']:.4f} "
        f"| {result['final_test_recall']:.4f} "
        f"| {result['final_test_f1']:.4f} "
        f"| {result['best_f1']:.4f} "
        f"| {result['best_epoch']} "
        f"| {result['elapsed_s']:.0f} "
        f"| {notes} "
        f"|\n"
    )

    with open(log_path, "a") as f:
        f.write(row)

    print(f"\n  📝 Logged run {run_id} to {log_path}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Sweep Configurations
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SWEEP_CONFIGS = [
    # run_id, name, overrides
    (1, "baseline GRU", dict(arch="gru", hidden_dim=64, fc_dim=64, lr=3e-4)),
    (2, "GRU hidden=128", dict(arch="gru", hidden_dim=128, fc_dim=128, lr=3e-4)),
    (3, "GRU 2-layer", dict(arch="gru_2layer", hidden_dim=128, fc_dim=128, lr=3e-4)),
    (4, "GRU seq=32", dict(arch="gru", hidden_dim=128, fc_dim=128, seq_len=32, lr=3e-4)),
    (5, "GRU seq=128", dict(arch="gru", hidden_dim=128, fc_dim=128, seq_len=128, lr=3e-4)),
    (6, "GRU lr=1e-3", dict(arch="gru", hidden_dim=128, fc_dim=128, lr=1e-3)),
    (7, "GRU lr=1e-4", dict(arch="gru", hidden_dim=128, fc_dim=128, lr=1e-4)),
    (8, "GRU hidden=256", dict(arch="gru", hidden_dim=256, fc_dim=128, lr=3e-4)),
    (9, "GRU buy_wt=1.0", dict(arch="gru", hidden_dim=128, fc_dim=128, lr=3e-4, buy_weight_scale=1.0)),
    (10, "MLP baseline", dict(arch="mlp", hidden_dim=128, fc_dim=128, lr=3e-4)),
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Main
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def run_single_experiment(
    run_id: int,
    name: str,
    cfg: TrainCfg,
) -> Dict[str, Any]:
    """Run a single experiment: load data, train, evaluate, log."""
    print(f"\n{'#' * 60}")
    print(f"  Run {run_id}: {name}")
    print(f"  arch={cfg.arch} hidden={cfg.hidden_dim} fc={cfg.fc_dim}")
    print(f"  seq_len={cfg.seq_len} lr={cfg.lr} epochs={cfg.epochs}")
    print(f"{'#' * 60}")

    # Build dataset
    pipe_cfg = PipelineCfg(
        strategy=cfg.strategy,
        seq_len=cfg.seq_len,
        stride=cfg.stride,
    )
    data = build_dataset(pipe_cfg, max_days=cfg.max_days)

    if len(data["X_train"]) == 0:
        print("  ⚠️ No training data — skipping.")
        return {}

    # Train
    result = train_and_eval(cfg, data["X_train"], data["y_train"],
                            data["X_test"], data["y_test"],
                            run_name=name)

    # Log
    append_experiment_log(
        run_id=run_id,
        name=name,
        cfg=cfg,
        result=result,
        train_days=data["train_days"],
        test_days=data["test_days"],
    )

    return result


def main():
    parser = argparse.ArgumentParser(description="RNN Behavior Cloning Training")
    parser.add_argument("--arch", default="gru", choices=list(MODEL_REGISTRY.keys()))
    parser.add_argument("--hidden-dim", type=int, default=128)
    parser.add_argument("--fc-dim", type=int, default=128)
    parser.add_argument("--seq-len", type=int, default=64)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--strategy", default="volume", choices=["volume", "time"])
    parser.add_argument("--buy-weight-scale", type=float, default=0.5)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--days", type=int, default=None, help="Max days to load")
    parser.add_argument("--sweep", action="store_true", help="Run full hyperparameter sweep")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--wandb", action="store_true", help="Enable Weights & Biases logging")
    parser.add_argument("--wandb-project", default="capstone-rnn-bc", help="W&B project name")
    args = parser.parse_args()

    print("=" * 60)
    print("  RNN Behavior Cloning — AAPL LOBSTER L5")
    print("=" * 60)
    print(f"  JAX backend: {jax.default_backend()}")
    print(f"  JAX devices: {jax.devices()}")

    if args.sweep:
        print(f"\n  Running {len(SWEEP_CONFIGS)} sweep configurations...")
        results = []
        for run_id, name, overrides in SWEEP_CONFIGS:
            cfg = TrainCfg(
                epochs=args.epochs,
                strategy=args.strategy,
                seed=args.seed,
                max_days=args.days,
                use_wandb=args.wandb,
                wandb_project=args.wandb_project,
                **overrides,
            )
            r = run_single_experiment(run_id, name, cfg)
            results.append((name, r))

        # Summary
        print("\n" + "=" * 60)
        print("  SWEEP SUMMARY")
        print("=" * 60)
        print(f"  {'Name':<25}  {'TestAcc':>8}  {'F1':>6}  {'Prec':>6}  {'Rec':>6}  {'Time':>6}")
        print("  " + "-" * 60)
        for name, r in results:
            if r:
                print(f"  {name:<25}  {r.get('final_test_acc',0):8.4f}  "
                      f"{r.get('final_test_f1',0):6.4f}  "
                      f"{r.get('final_test_precision',0):6.4f}  "
                      f"{r.get('final_test_recall',0):6.4f}  "
                      f"{r.get('elapsed_s',0):6.0f}s")
    else:
        cfg = TrainCfg(
            arch=args.arch,
            hidden_dim=args.hidden_dim,
            fc_dim=args.fc_dim,
            seq_len=args.seq_len,
            lr=args.lr,
            epochs=args.epochs,
            batch_size=args.batch_size,
            strategy=args.strategy,
            buy_weight_scale=args.buy_weight_scale,
            dropout_rate=args.dropout,
            seed=args.seed,
            max_days=args.days,
            use_wandb=args.wandb,
            wandb_project=args.wandb_project,
        )
        run_single_experiment(1, f"{args.arch} default", cfg)


if __name__ == "__main__":
    main()
