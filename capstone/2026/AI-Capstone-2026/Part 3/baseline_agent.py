"""
Baseline execution agents for VWAP/TWAP execution tasks.

Strategies map to tasks:
- strategy="time" → TWAP task (benchmark: avg mid-price at each step)
- strategy="volume" → VWAP task (benchmark: volume-weighted avg trade price)
"""

from typing import Dict, Tuple

ACTION_HOLD = 0
ACTION_MARKET_BUY = 1
ACTION_MARKET_SELL = 2
ACTION_LIMIT_BUY = 3
ACTION_LIMIT_SELL = 4

ACTION_NAMES = {0: "HOLD", 1: "MARKET_BUY", 2: "MARKET_SELL", 3: "LIMIT_BUY", 4: "LIMIT_SELL"}


class BaselineAgent:
    """Baseline execution agent for VWAP/TWAP tasks.

    Use strategy="time" for TWAP task, strategy="volume" for VWAP task.
    """

    def __init__(
        self,
        strategy: str = "time",
        total_qty: int = 100,
        batch_size: int = 10,
        total_steps: int = 100,
        use_limit_orders: bool = False,
        aggression_factor: float = 1.0,
        verbose: bool = False,
        total_market_volume: int = 0,
    ):
        assert strategy in ("time", "volume"), f"Unknown strategy: {strategy}"
        self.strategy = strategy
        self.total_qty = total_qty
        self.batch_size = batch_size
        self.total_steps = total_steps
        self.use_limit_orders = use_limit_orders
        self.aggression_factor = aggression_factor
        self.verbose = verbose
        # Total market volume over the horizon (known from historical data).
        # When > 0, VWAP uses exact volume fraction instead of an estimate.
        self.total_market_volume = total_market_volume

        self.num_batches = (total_qty + batch_size - 1) // batch_size
        self.execution_interval = total_steps / self.num_batches if self.num_batches > 0 else float('inf')

        self.current_step = 0
        self.batches_executed = 0
        self.prev_market_volume = 0
        self.step_volumes = []

    def _get_volume_progress(self, time_remaining_pct: float, market_volume: int = 0) -> float:
        """Return fraction of market volume elapsed, used to pace VWAP execution.

        If total_market_volume is known (historical simulation), we use the exact
        fraction: market_volume / total_market_volume. Otherwise we fall back to
        a heuristic that estimates the total from the recent per-step volume rate.
        """
        time_elapsed_pct = 1.0 - time_remaining_pct

        if market_volume <= 0:
            return time_elapsed_pct

        # --- Exact path (preferred): total horizon volume is known upfront ---
        if self.total_market_volume > 0:
            return min(market_volume / self.total_market_volume, 1.0)

        # --- Fallback: estimate total volume from recent per-step rate ---
        step_volume = market_volume - self.prev_market_volume
        self.prev_market_volume = market_volume
        self.step_volumes.append(step_volume)

        steps_elapsed = len(self.step_volumes)
        if steps_elapsed < 2:
            return time_elapsed_pct

        lookback = min(10, steps_elapsed)
        recent_avg = sum(self.step_volumes[-lookback:]) / lookback
        steps_remaining = self.total_steps - steps_elapsed
        estimated_remaining = recent_avg * steps_remaining
        estimated_total = market_volume + estimated_remaining

        if estimated_total <= 0:
            return time_elapsed_pct

        return market_volume / estimated_total

    def get_action(
        self,
        features: Dict[str, float],
        remaining_qty: int = 0,
        time_remaining_pct: float = 1.0,
        direction: str = "buy",
        market_volume: int = 0,
        **kwargs
    ) -> Tuple[int, str]:
        if remaining_qty <= 0:
            self.current_step += 1
            return ACTION_HOLD, "HOLD"

        if self.strategy == "time":
            expected_batches = int((self.current_step + 1) / self.execution_interval)
            progress = (self.current_step + 1) / self.total_steps
        else:
            progress = self._get_volume_progress(time_remaining_pct, market_volume)
            expected_batches = int(progress * self.num_batches * self.aggression_factor)

        expected_batches = min(expected_batches, self.num_batches)

        if self.batches_executed < expected_batches:
            if self.use_limit_orders:
                action = ACTION_LIMIT_BUY if direction == "buy" else ACTION_LIMIT_SELL
            else:
                action = ACTION_MARKET_BUY if direction == "buy" else ACTION_MARKET_SELL
            self.batches_executed += 1
        else:
            action = ACTION_HOLD

        self.current_step += 1
        action_str = ACTION_NAMES[action]

        if self.verbose:
            print(f"[Baseline-{self.strategy.upper()}] step={self.current_step-1}, "
                  f"progress={progress:.1%}, "
                  f"batches={self.batches_executed}/{self.num_batches}, action={action_str}")

        return action, action_str

    def reset(self):
        self.current_step = 0
        self.batches_executed = 0
        self.prev_market_volume = 0
        self.step_volumes = []
        # Note: total_market_volume is intentionally NOT reset — it is a
        # property of the horizon, not of a single execution run.
