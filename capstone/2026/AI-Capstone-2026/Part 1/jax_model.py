# python
"""
Simple MNIST training script using JAX + Flax + Optax.

Save as: Part%201/jax_model.py
"""

from typing import Any, Tuple
import time

import jax
import jax.numpy as jnp
from flax import linen as nn
from flax.training import train_state, checkpoints
import optax
import tensorflow as tf
import tensorflow_datasets as tfds
import numpy as np


class CNN(nn.Module):
    """Simple CNN for MNIST classification."""
    num_classes: int = 10

    @nn.compact
    def __call__(self, x, train: bool = True):
        x = x[..., None]  # add channel dim: (B,28,28,1)
        x = x.astype(jnp.float32) / 255.0
        x = nn.Conv(features=32, kernel_size=(3, 3))(x)
        x = nn.relu(x)
        x = nn.max_pool(x, (2, 2), (2, 2))
        x = nn.Conv(features=64, kernel_size=(3, 3))(x)
        x = nn.relu(x)
        x = nn.max_pool(x, (2, 2), (2, 2))
        x = x.reshape((x.shape[0], -1))
        x = nn.Dense(features=128)(x)
        x = nn.relu(x)
        x = nn.Dropout(0.5)(x, deterministic=not train)
        x = nn.Dense(features=self.num_classes)(x)
        return x


def create_train_state(rng, model, learning_rate):
    # Split RNG to get one for dropout during initialization
    init_rng, dropout_rng = jax.random.split(rng)
    params = model.init({'params': init_rng, 'dropout': dropout_rng}, jnp.ones([1, 28, 28]), train=True)
    tx = optax.adam(learning_rate)
    return train_state.TrainState.create(apply_fn=model.apply, params=params, tx=tx)


def cross_entropy_loss(logits, labels):
    one_hot = jax.nn.one_hot(labels, logits.shape[-1])
    return -jnp.mean(jnp.sum(one_hot * jax.nn.log_softmax(logits), axis=-1))


def compute_metrics(logits, labels):
    loss = cross_entropy_loss(logits, labels)
    accuracy = jnp.mean(jnp.argmax(logits, -1) == labels)
    return {'loss': loss, 'accuracy': accuracy}


@jax.jit
def train_step(state: train_state.TrainState, batch: Tuple[jnp.ndarray, jnp.ndarray], rng):
    imgs, labels = batch

    def loss_fn(params):
        logits = state.apply_fn(params, imgs, train=True, rngs={'dropout': rng})
        loss = cross_entropy_loss(logits, labels)
        return loss, logits

    grad_fn = jax.value_and_grad(loss_fn, has_aux=True)
    (loss, logits), grads = grad_fn(state.params)
    state = state.apply_gradients(grads=grads)
    metrics = compute_metrics(logits, labels)
    return state, metrics


@jax.jit
def eval_step(state: train_state.TrainState, batch: Tuple[jnp.ndarray, jnp.ndarray]):
    imgs, labels = batch
    logits = state.apply_fn(state.params, imgs, train=False)
    return compute_metrics(logits, labels)


def prepare_ds(split, batch_size, shuffle=False, seed=0):
    ds = tfds.load('mnist', split=split, as_supervised=True, shuffle_files=shuffle)
    ds = ds.map(lambda img, lbl: (tf.cast(img, tf.float32), lbl))
    if shuffle:
        ds = ds.shuffle(10_000, seed=seed)
    ds = ds.batch(batch_size)
    ds = ds.prefetch(tf.data.AUTOTUNE)
    return tfds.as_numpy(ds)


def train_and_evaluate(
    num_epochs: int = 5,
    batch_size: int = 128,
    learning_rate: float = 1e-3,
    save_checkpoints: bool = False
):
    # data loaders
    train_ds = prepare_ds('train', batch_size, shuffle=True, seed=42)
    test_ds = prepare_ds('test', batch_size, shuffle=False)

    # model and state
    rng = jax.random.PRNGKey(0)
    rng, init_rng = jax.random.split(rng)
    model = CNN()
    state = create_train_state(init_rng, model, learning_rate)

    # Track best model
    best_test_acc = 0.0
    best_state = None

    # training loop
    for epoch in range(1, num_epochs + 1):
        start_time = time.time()
        # Train
        train_metrics = []
        for batch in train_ds:
            imgs, labels = batch
            # convert to jnp arrays; ensure shape (B,28,28)
            imgs = jnp.asarray(imgs).reshape(-1, 28, 28)
            labels = jnp.asarray(labels)
            rng, step_rng = jax.random.split(rng)
            state, metrics = train_step(state, (imgs, labels), step_rng)
            train_metrics.append(metrics)

        train_loss = np.mean([m['loss'] for m in train_metrics])
        train_acc = np.mean([m['accuracy'] for m in train_metrics])

        # Eval
        test_metrics = []
        for batch in test_ds:
            imgs, labels = batch
            imgs = jnp.asarray(imgs).reshape(-1, 28, 28)
            labels = jnp.asarray(labels)
            metrics = eval_step(state, (imgs, labels))
            test_metrics.append(metrics)

        test_loss = np.mean([m['loss'] for m in test_metrics])
        test_acc = np.mean([m['accuracy'] for m in test_metrics])

        epoch_time = time.time() - start_time
        print(f"Epoch {epoch:03d} time {epoch_time:.2f}s "
              f"train_loss {train_loss:.4f} train_acc {train_acc:.4f} "
              f"test_loss {test_loss:.4f} test_acc {test_acc:.4f}")

        # Keep track of best model
        if test_acc > best_test_acc:
            best_test_acc = test_acc
            best_state = state
            print(f"  → New best accuracy: {test_acc:.4f}")

        # Optional disk saving
        if save_checkpoints:
            import os
            import pickle
            os.makedirs('./mnist_checkpoints', exist_ok=True)
            with open(f'./mnist_checkpoints/model_params_epoch_{epoch}.pkl', 'wb') as f:
                pickle.dump(state.params, f)

    print(f"\nTraining completed! Best test accuracy: {best_test_acc:.4f}")
    return best_state  # Return the best model for immediate use


if __name__ == '__main__':
    # Train and get the best model
    best_model = train_and_evaluate(num_epochs=3, batch_size=128, learning_rate=1e-3)
    
    # Example: Use the model immediately for inference
    # You can now use `best_model` for predictions without any disk I/O