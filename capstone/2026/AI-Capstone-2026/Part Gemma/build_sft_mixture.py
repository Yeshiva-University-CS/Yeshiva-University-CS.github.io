#!/usr/bin/env python3
"""
Build the 100K SFT Mixture Dataset
====================================

Combines three datasets into a single 100,000-row SFT dataset with unified
OpenAI `messages` format ([{role, content}]), exported as Parquet.

Mixture Recipe:
  1. Logic Core (60%):  60,000 rows from PrimeIntellect/SYNTHETIC-2-SFT-verified
  2. Conversational Glue (30%): 30,000 rows from Magpie-Align/Magpie-Llama-3.1-Pro-300K-Filtered
  3. Human Element (10%):  10,000 rows from allenai/WildChat-4.8M (non-toxic only)

Output: A single Parquet file at:
  /home/manny/AI-Capstone-2026/AI-Capstone-2026/Datasets/sft_100k_mixture/train.parquet

Usage:
  python3 "Part Gemma/build_sft_mixture.py"
"""

import os
import sys
import json
import random
import time
from pathlib import Path

# ─── Configuration ──────────────────────────────────────────────────────────
SEED = 42
HF_TOKEN = os.environ.get("HF_TOKEN", "REDACTED")

OUTPUT_DIR = Path("/home/manny/AI-Capstone-2026/AI-Capstone-2026/Datasets/sft_100k_mixture")

SOURCES = {
    "synthetic2": {
        "hf_path": "PrimeIntellect/SYNTHETIC-2-SFT-verified",
        "split": "train",
        "target_rows": 60_000,
        "description": "Logic Core — strict reasoning, math, coding",
    },
    "magpie": {
        "hf_path": "Magpie-Align/Magpie-Llama-3.1-Pro-300K-Filtered",
        "split": "train",
        "target_rows": 30_000,
        "description": "Conversational Glue — multi-turn fluidity, tone alignment",
    },
    "wildchat": {
        "hf_path": "allenai/WildChat-4.8M",
        "split": "train",
        "target_rows": 10_000,
        "description": "Human Element — ambiguity, typos, real-world prompts",
    },
}

TOTAL_TARGET = sum(s["target_rows"] for s in SOURCES.values())
assert TOTAL_TARGET == 100_000, f"Target mismatch: {TOTAL_TARGET}"


# ─── Format Converters ─────────────────────────────────────────────────────

def convert_synthetic2(row):
    """SYNTHETIC-2-SFT-verified: already in OpenAI format [{role, content}]."""
    messages = row["messages"]
    # Validate structure
    if not messages or len(messages) < 2:
        return None
    for msg in messages:
        if "role" not in msg or "content" not in msg:
            return None
        if not msg["content"] or not msg["content"].strip():
            return None
    return {
        "messages": [{"role": m["role"], "content": m["content"]} for m in messages],
        "source": "synthetic2",
    }


def convert_magpie(row):
    """Magpie: conversations use {from: "human"/"gpt", value} format."""
    convos = row.get("conversations")
    if not convos or len(convos) < 2:
        return None

    role_map = {"human": "user", "gpt": "assistant", "system": "system"}
    messages = []
    for turn in convos:
        role = role_map.get(turn.get("from"))
        content = turn.get("value", "")
        if role is None or not content or not content.strip():
            return None
        messages.append({"role": role, "content": content})

    if not messages:
        return None
    return {
        "messages": messages,
        "source": "magpie",
    }


def convert_wildchat(row):
    """WildChat: conversation has {role, content, toxic, ...} — filter toxic."""
    # Top-level toxic flag
    if row.get("toxic", False):
        return None

    conversation = row.get("conversation")
    if not conversation or len(conversation) < 2:
        return None

    # Filter English-only for consistency with our tokenizer
    if row.get("language", "").lower() != "english":
        return None

    messages = []
    for turn in conversation:
        # Skip turns flagged as toxic
        if turn.get("toxic", False):
            return None

        role = turn.get("role")
        content = turn.get("content", "")
        if role not in ("user", "assistant", "system"):
            return None
        if not content or not content.strip():
            return None
        messages.append({"role": role, "content": content})

    if len(messages) < 2:
        return None
    return {
        "messages": messages,
        "source": "wildchat",
    }


CONVERTERS = {
    "synthetic2": convert_synthetic2,
    "magpie": convert_magpie,
    "wildchat": convert_wildchat,
}


# ─── Main ───────────────────────────────────────────────────────────────────

def main():
    try:
        from datasets import load_dataset
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Install with: pip install datasets pyarrow")
        sys.exit(1)

    random.seed(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    all_rows = []

    for source_name, source_cfg in SOURCES.items():
        target = source_cfg["target_rows"]
        converter = CONVERTERS[source_name]

        print(f"\n{'='*70}")
        print(f"  [{source_name.upper()}] {source_cfg['description']}")
        print(f"  Dataset: {source_cfg['hf_path']}")
        print(f"  Target:  {target:,} rows")
        print(f"{'='*70}")

        t0 = time.time()

        # Stream to avoid downloading the entire dataset
        print(f"  Loading dataset (streaming)...")
        ds = load_dataset(
            source_cfg["hf_path"],
            split=source_cfg["split"],
            streaming=True,
            token=HF_TOKEN,
        )

        # For WildChat, we need to shuffle to get diverse samples
        # For others, we take from the top then shuffle our selection
        if source_name == "wildchat":
            # WildChat is huge (4.8M) — we need to be selective
            # Shuffle the stream with a large buffer to get diverse English samples
            ds = ds.shuffle(seed=SEED, buffer_size=50_000)

        collected = []
        skipped = 0
        seen = 0

        for row in ds:
            seen += 1
            converted = converter(row)
            if converted is None:
                skipped += 1
                continue
            collected.append(converted)

            if len(collected) % 5000 == 0:
                elapsed = time.time() - t0
                print(f"    Collected {len(collected):,}/{target:,} "
                      f"(seen {seen:,}, skipped {skipped:,}) "
                      f"[{elapsed:.0f}s]")

            if len(collected) >= target:
                break

        elapsed = time.time() - t0
        print(f"  ✓ Collected {len(collected):,} rows "
              f"(seen {seen:,}, skipped {skipped:,}) in {elapsed:.1f}s")

        if len(collected) < target:
            print(f"  ⚠ WARNING: Only got {len(collected):,}/{target:,} rows!")

        all_rows.extend(collected)

    # ── Shuffle the combined dataset ──
    print(f"\n{'='*70}")
    print(f"  COMBINING & SHUFFLING")
    print(f"{'='*70}")

    random.shuffle(all_rows)

    # ── Stats ──
    source_counts = {}
    for row in all_rows:
        src = row["source"]
        source_counts[src] = source_counts.get(src, 0) + 1

    print(f"\n  Total rows: {len(all_rows):,}")
    for src, count in sorted(source_counts.items()):
        pct = 100 * count / len(all_rows)
        print(f"    {src:15s}: {count:>7,} ({pct:.1f}%)")

    # ── Message length stats ──
    msg_counts = [len(r["messages"]) for r in all_rows]
    print(f"\n  Messages per example:")
    print(f"    min: {min(msg_counts)}, max: {max(msg_counts)}, "
          f"avg: {sum(msg_counts)/len(msg_counts):.1f}")

    # ── Export to Parquet ──
    print(f"\n{'='*70}")
    print(f"  EXPORTING TO PARQUET")
    print(f"{'='*70}")

    # Build the Parquet file with a `messages` column (list of structs)
    messages_list = []
    source_list = []
    for row in all_rows:
        # Serialize messages as JSON string for maximum compatibility
        messages_list.append(json.dumps(row["messages"], ensure_ascii=False))
        source_list.append(row["source"])

    # Also create a structured version
    structured_messages = []
    for row in all_rows:
        structured_messages.append(row["messages"])

    # Create PyArrow table with proper nested type
    msg_struct = pa.struct([
        pa.field("role", pa.string()),
        pa.field("content", pa.string()),
    ])

    # Build the table
    table = pa.table({
        "messages": pa.array(structured_messages, type=pa.list_(msg_struct)),
        "source": pa.array(source_list, type=pa.string()),
    })

    output_path = OUTPUT_DIR / "train.parquet"
    pq.write_table(table, str(output_path), compression="snappy")

    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"\n  ✓ Written to: {output_path}")
    print(f"  ✓ File size:  {file_size_mb:.1f} MB")
    print(f"  ✓ Total rows: {len(all_rows):,}")

    # ── Verify readback ──
    print(f"\n  Verifying readback...")
    verify_table = pq.read_table(str(output_path))
    print(f"  ✓ Readback OK: {verify_table.num_rows:,} rows, "
          f"{verify_table.num_columns} columns")
    print(f"  ✓ Schema: {verify_table.schema}")

    # Print a sample
    print(f"\n  Sample row (index 0):")
    sample = verify_table.to_pydict()
    msgs = sample["messages"][0]
    src = sample["source"][0]
    print(f"    source: {src}")
    print(f"    messages ({len(msgs)} turns):")
    for m in msgs[:3]:  # Show first 3 turns
        role = m["role"] if isinstance(m, dict) else m.as_py()["role"] if hasattr(m, 'as_py') else str(m)
        content_preview = (m["content"] if isinstance(m, dict) else str(m))[:100]
        print(f"      [{role}]: {content_preview}...")

    print(f"\n{'='*70}")
    print(f"  DONE! SFT mixture dataset ready at:")
    print(f"  {output_path}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
