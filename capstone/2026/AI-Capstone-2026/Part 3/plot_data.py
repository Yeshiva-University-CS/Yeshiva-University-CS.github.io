"""
plot_data.py — Visualize bc_twap_2h_5m.csv and bc_vwap_2h_5m.csv.

Produces:
  plots/buy_timing_twap.png   — mid-price over decision steps + BUY markers (TWAP)
  plots/buy_timing_vwap.png   — mid-price over decision steps + BUY markers (VWAP)
  plots/label_distribution.png — HOLD vs BUY counts for TWAP and VWAP

Run from Part 3 Manny/ with:
    uv run python plot_data.py
"""

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "plots")
os.makedirs(OUT_DIR, exist_ok=True)


def load_csv(path: str) -> pd.DataFrame:
    if not os.path.isabs(path):
        path = os.path.join(SCRIPT_DIR, path)
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found: {path}  — run data-generator.py first.")
    return pd.read_csv(path)


def plot_buy_timing(df: pd.DataFrame, strategy_label: str, fname: str):
    """Mid-price time series at every decision step, with BUY markers."""
    fig, ax = plt.subplots(figsize=(13, 4.5))

    t    = df["t_decision"].values
    mid  = df["mid"].values
    buys = df["label"].values == 1

    # Mid-price line
    ax.plot(t, mid, color="#888888", linewidth=1.2, label="Mid price", zorder=1)

    # BUY signals
    if buys.any():
        ax.scatter(t[buys], mid[buys], marker="^", color="green",
                   s=120, zorder=3, label=f"BUY  (n={buys.sum()})",
                   edgecolors="darkgreen", linewidths=0.8)

    # HOLD markers (small, subtle)
    holds = ~buys
    ax.scatter(t[holds], mid[holds], marker="o", color="#aaaaaa",
               s=30, zorder=2, label=f"HOLD  (n={holds.sum()})",
               alpha=0.6)

    # Annotate each step with remaining_qty
    for _, row in df.iterrows():
        ax.annotate(f"rem={int(row['remaining_qty'])}",
                    xy=(row["t_decision"], row["mid"]),
                    xytext=(0, 10), textcoords="offset points",
                    fontsize=6, ha="center", color="#444444")

    ax.set_xlabel("Time (seconds after midnight)")
    ax.set_ylabel("Mid Price ($)")
    ax.set_title(f"{strategy_label} — Buy Timing over 2-Hour Horizon "
                 f"(5-min decision steps)",
                 fontsize=12, fontweight="bold")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.2)

    # Secondary x-axis in minutes from start
    t0 = t[0]
    ax2 = ax.twiny()
    ax2.set_xlim(ax.get_xlim())
    tick_t = t
    ax2.set_xticks(tick_t)
    ax2.set_xticklabels([f"{int((tt - t0)/60)}m" for tt in tick_t],
                        fontsize=7, rotation=45)
    ax2.set_xlabel("Minutes from horizon start", fontsize=8)

    plt.tight_layout()
    plt.savefig(fname, dpi=140, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {fname}")


def plot_label_distribution(df_twap: pd.DataFrame, df_vwap: pd.DataFrame, fname: str):
    """Grouped bar chart: HOLD vs BUY for TWAP and VWAP."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    fig.suptitle("Label Distribution (2-Hour Horizon, 5-Min Steps)",
                 fontsize=13, fontweight="bold")

    for ax, df, title, color_buy in zip(
        axes,
        [df_twap, df_vwap],
        ["TWAP", "VWAP"],
        ["#4C72B0", "#DD8452"],
    ):
        counts = df["label"].value_counts().sort_index()
        labels = ["HOLD" if i == 0 else "BUY" for i in counts.index]
        colors = ["#cccccc" if i == 0 else color_buy for i in counts.index]

        bars = ax.bar(labels, counts.values, color=colors,
                      edgecolor="white", linewidth=1.2)
        for bar, val in zip(bars, counts.values):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.15,
                    str(val), ha="center", va="bottom", fontsize=11, fontweight="bold")

        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Count" if ax is axes[0] else "")
        ax.set_ylim(0, max(counts.values) * 1.3)
        ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(fname, dpi=140, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {fname}")


def plot_remaining_qty(df_twap: pd.DataFrame, df_vwap: pd.DataFrame, fname: str):
    """How remaining quantity decays over decision steps for TWAP and VWAP."""
    fig, ax = plt.subplots(figsize=(10, 4))

    steps_t = df_twap["k"].values
    steps_v = df_vwap["k"].values

    ax.step(steps_t, df_twap["remaining_qty"].values, where="mid",
            label="TWAP", color="#4C72B0", linewidth=2)
    ax.step(steps_v, df_vwap["remaining_qty"].values, where="mid",
            label="VWAP", color="#DD8452", linewidth=2, linestyle="--")

    ax.set_xlabel("Decision Step (5-min intervals)")
    ax.set_ylabel("Remaining Quantity (shares)")
    ax.set_title("Remaining Quantity Decay — TWAP vs VWAP",
                 fontsize=12, fontweight="bold")
    ax.legend()
    ax.grid(alpha=0.25)

    plt.tight_layout()
    plt.savefig(fname, dpi=140, bbox_inches="tight")
    plt.close()
    print(f"  Saved → {fname}")


def main():
    df_twap = load_csv("bc_twap_2h_5m.csv")
    df_vwap = load_csv("bc_vwap_2h_5m.csv")

    print(f"TWAP: {len(df_twap)} rows | "
          f"HOLD={int((df_twap['label']==0).sum())}  BUY={int((df_twap['label']==1).sum())}")
    print(f"VWAP: {len(df_vwap)} rows | "
          f"HOLD={int((df_vwap['label']==0).sum())}  BUY={int((df_vwap['label']==1).sum())}")

    plot_buy_timing(df_twap, "TWAP",
                    os.path.join(OUT_DIR, "buy_timing_twap.png"))
    plot_buy_timing(df_vwap, "VWAP",
                    os.path.join(OUT_DIR, "buy_timing_vwap.png"))
    plot_label_distribution(df_twap, df_vwap,
                            os.path.join(OUT_DIR, "label_distribution.png"))
    plot_remaining_qty(df_twap, df_vwap,
                       os.path.join(OUT_DIR, "remaining_qty.png"))

    print(f"\nAll plots saved to ./{OUT_DIR}/")


if __name__ == "__main__":
    main()
