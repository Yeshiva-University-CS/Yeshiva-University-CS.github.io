"""
models.py — GRU-based Actor-Only RNN for Behavior Cloning (Flax NNX).

Architecture adapted from JaxMARL ActorCriticRNN:
  - Removed critic head entirely
  - Kept: Dense embedding → GRU backbone → Actor head (logits)
  - Uses Flax NNX (not Linen) for PyTorch-like mutable API

Input:  (batch, seq_len, n_features)   e.g. (32, 64, 33)
Hidden: (batch, hidden_dim)            e.g. (32, 128)
Output: (batch, seq_len, num_classes)  e.g. (32, 64, 2)

Usage:
    uv run python "Part 4/models.py"   # smoke test with dummy data
"""

from __future__ import annotations

from typing import Any

import jax
import jax.numpy as jnp
from flax import nnx


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ActorRNN — GRU-based actor-only model
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ActorRNN(nnx.Module):
    """
    GRU-based actor-only RNN for behavior cloning.

    Architecture:
        obs → Dense(fc_dim) → ReLU
            → GRU(hidden_dim)
            → Dense(fc_dim) → ReLU
            → Dense(num_classes) → logits

    Adapted from JaxMARL ActorCriticRNN with critic head removed.
    """

    def __init__(
        self,
        n_features: int,
        num_classes: int = 2,
        fc_dim: int = 128,
        hidden_dim: int = 128,
        dropout_rate: float = 0.1,
        *,
        rngs: nnx.Rngs,
    ):
        self.n_features = n_features
        self.num_classes = num_classes
        self.fc_dim = fc_dim
        self.hidden_dim = hidden_dim
        self.dropout_rate = dropout_rate

        # Embedding layer: obs → fc_dim
        self.embed = nnx.Linear(n_features, fc_dim, rngs=rngs)
        self.embed_ln = nnx.LayerNorm(fc_dim, rngs=rngs)
        self.embed_drop = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        # GRU backbone
        self.gru_cell = nnx.GRUCell(
            in_features=fc_dim,
            hidden_features=hidden_dim,
            rngs=rngs,
        )
        self.gru = nnx.RNN(self.gru_cell)

        # Actor head: hidden → logits
        self.actor_dense = nnx.Linear(hidden_dim, fc_dim, rngs=rngs)
        self.actor_ln = nnx.LayerNorm(fc_dim, rngs=rngs)
        self.actor_drop = nnx.Dropout(rate=dropout_rate, rngs=rngs)
        self.actor_out = nnx.Linear(fc_dim, num_classes, rngs=rngs)

    def __call__(
        self,
        x: jax.Array,
        *,
        train: bool = True,
    ) -> jax.Array:
        """
        Forward pass over a sequence.

        Parameters
        ----------
        x : jax.Array, shape (batch, seq_len, n_features)
        train : bool, whether to apply dropout

        Returns
        -------
        logits : jax.Array, shape (batch, seq_len, num_classes)
        """
        # Embedding
        h = self.embed(x)                  # (B, T, fc_dim)
        h = self.embed_ln(h)
        h = nnx.relu(h)
        if train:
            h = self.embed_drop(h)

        # GRU over sequence
        h = self.gru(h)                    # (B, T, hidden_dim)

        # Actor head
        logits = self.actor_dense(h)       # (B, T, fc_dim)
        logits = self.actor_ln(logits)
        logits = nnx.relu(logits)
        if train:
            logits = self.actor_drop(logits)
        logits = self.actor_out(logits)    # (B, T, num_classes)

        return logits

    def init_carry(self, batch_size: int) -> jax.Array:
        """Initialize GRU hidden state (zeros)."""
        return jnp.zeros((batch_size, self.hidden_dim))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Two-layer GRU variant
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ActorRNN2Layer(nnx.Module):
    """
    2-layer GRU variant — stacks two GRU layers for deeper sequence processing.
    """

    def __init__(
        self,
        n_features: int,
        num_classes: int = 2,
        fc_dim: int = 128,
        hidden_dim: int = 128,
        dropout_rate: float = 0.1,
        *,
        rngs: nnx.Rngs,
    ):
        self.hidden_dim = hidden_dim

        # Embedding
        self.embed = nnx.Linear(n_features, fc_dim, rngs=rngs)
        self.embed_ln = nnx.LayerNorm(fc_dim, rngs=rngs)
        self.embed_drop = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        # GRU layer 1
        self.gru_cell_1 = nnx.GRUCell(in_features=fc_dim, hidden_features=hidden_dim, rngs=rngs)
        self.gru_1 = nnx.RNN(self.gru_cell_1)
        self.gru_ln_1 = nnx.LayerNorm(hidden_dim, rngs=rngs)
        self.gru_drop_1 = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        # GRU layer 2
        self.gru_cell_2 = nnx.GRUCell(in_features=hidden_dim, hidden_features=hidden_dim, rngs=rngs)
        self.gru_2 = nnx.RNN(self.gru_cell_2)

        # Actor head
        self.actor_dense = nnx.Linear(hidden_dim, fc_dim, rngs=rngs)
        self.actor_ln = nnx.LayerNorm(fc_dim, rngs=rngs)
        self.actor_drop = nnx.Dropout(rate=dropout_rate, rngs=rngs)
        self.actor_out = nnx.Linear(fc_dim, num_classes, rngs=rngs)

    def __call__(self, x: jax.Array, *, train: bool = True) -> jax.Array:
        h = self.embed(x)
        h = self.embed_ln(h)
        h = nnx.relu(h)
        if train:
            h = self.embed_drop(h)

        # GRU layer 1
        h = self.gru_1(h)
        h = self.gru_ln_1(h)
        if train:
            h = self.gru_drop_1(h)

        # GRU layer 2
        h = self.gru_2(h)

        # Actor head
        logits = self.actor_dense(h)
        logits = self.actor_ln(logits)
        logits = nnx.relu(logits)
        if train:
            logits = self.actor_drop(logits)
        logits = self.actor_out(logits)
        return logits


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MLP Baseline (for comparison with Part 3)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class MLPActor(nnx.Module):
    """Simple MLP baseline (no recurrence) — equivalent to Part 3's SimpleDNN."""

    def __init__(
        self,
        n_features: int,
        num_classes: int = 2,
        hidden_dim: int = 64,
        dropout_rate: float = 0.1,
        *,
        rngs: nnx.Rngs,
    ):
        self.dense1 = nnx.Linear(n_features, hidden_dim, rngs=rngs)
        self.ln1 = nnx.LayerNorm(hidden_dim, rngs=rngs)
        self.drop1 = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        self.dense2 = nnx.Linear(hidden_dim, hidden_dim, rngs=rngs)
        self.ln2 = nnx.LayerNorm(hidden_dim, rngs=rngs)
        self.drop2 = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        self.dense3 = nnx.Linear(hidden_dim, hidden_dim, rngs=rngs)
        self.ln3 = nnx.LayerNorm(hidden_dim, rngs=rngs)
        self.drop3 = nnx.Dropout(rate=dropout_rate, rngs=rngs)

        self.out = nnx.Linear(hidden_dim, num_classes, rngs=rngs)

    def __call__(self, x: jax.Array, *, train: bool = True) -> jax.Array:
        """x: (batch, seq_len, n_features) → logits: (batch, seq_len, num_classes)"""
        h = self.dense1(x)
        h = self.ln1(h)
        h = nnx.relu(h)
        if train:
            h = self.drop1(h)

        h = self.dense2(h)
        h = self.ln2(h)
        h = nnx.relu(h)
        if train:
            h = self.drop2(h)

        h = self.dense3(h)
        h = self.ln3(h)
        h = nnx.relu(h)
        if train:
            h = self.drop3(h)

        return self.out(h)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Model registry
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

MODEL_REGISTRY = {
    "gru": ActorRNN,
    "gru_2layer": ActorRNN2Layer,
    "mlp": MLPActor,
}


def create_model(
    arch: str,
    n_features: int,
    num_classes: int = 2,
    fc_dim: int = 128,
    hidden_dim: int = 128,
    dropout_rate: float = 0.1,
    seed: int = 42,
) -> nnx.Module:
    """Factory function to create a model by architecture name."""
    rngs = nnx.Rngs(seed)
    cls = MODEL_REGISTRY[arch]

    if arch == "mlp":
        return cls(
            n_features=n_features,
            num_classes=num_classes,
            hidden_dim=hidden_dim,
            dropout_rate=dropout_rate,
            rngs=rngs,
        )
    else:
        return cls(
            n_features=n_features,
            num_classes=num_classes,
            fc_dim=fc_dim,
            hidden_dim=hidden_dim,
            dropout_rate=dropout_rate,
            rngs=rngs,
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Smoke test
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

if __name__ == "__main__":
    print("=" * 60)
    print("  Model Smoke Test (Flax NNX)")
    print("=" * 60)

    N_FEATURES = 33
    SEQ_LEN = 64
    BATCH = 4

    dummy_x = jnp.ones((BATCH, SEQ_LEN, N_FEATURES))

    for arch_name in MODEL_REGISTRY:
        print(f"\n  --- {arch_name} ---")
        model = create_model(arch_name, N_FEATURES, seed=0)

        # Training forward pass
        logits = model(dummy_x, train=True)
        print(f"  Input shape:  {dummy_x.shape}")
        print(f"  Output shape: {logits.shape}")
        assert logits.shape == (BATCH, SEQ_LEN, 2), f"Bad shape: {logits.shape}"

        # Inference forward pass
        logits_eval = model(dummy_x, train=False)
        assert logits_eval.shape == (BATCH, SEQ_LEN, 2)

        # Parameter count
        params = nnx.state(model, nnx.Param)
        n_params = sum(p.size for p in jax.tree.leaves(params))
        print(f"  Parameters:   {n_params:,}")

    print("\n  ✓ All smoke tests passed.")
