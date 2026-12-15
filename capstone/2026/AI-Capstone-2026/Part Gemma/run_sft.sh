#!/bin/bash
# Quick SFT launcher for Gemma4-4B
# Run as: bash run_sft.sh [STEPS] [OUTPUT_PATH]

set -euo pipefail

STEPS="${1:-10000}"
OUTPUT_PATH="${2:-gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-sft}"
RUN_NAME="gemma4_4b_sft_$(date +%Y-%m-%d-%H-%M)"
MAXTEXT_ROOT="/home/manny/AI-Capstone-2026/AI-Capstone-2026/maxtext-main"

export PYTHONPATH="${MAXTEXT_ROOT}/src"
export HF_TOKEN="REDACTED"

echo "============================================================"
echo "  Gemma4-4B SFT Post-Training"
echo "  Steps:     ${STEPS}"
echo "  Output:    ${OUTPUT_PATH}/${RUN_NAME}"
echo "  Dataset:   TeamClaude/sft-100k-mixture"
echo "  Seq Len:   2048"
echo "  LR:        2e-5"
echo "============================================================"

cd "${MAXTEXT_ROOT}"

python3 -m maxtext.trainers.pre_train.train \
  src/maxtext/configs/post_train/gemma4_4b_sft.yml \
  run_name="${RUN_NAME}" \
  base_output_directory="${OUTPUT_PATH}" \
  hf_access_token="${HF_TOKEN}" \
  steps="${STEPS}" \
  load_parameters_path=gs://ml-capstone-2026-maxtext-richj-20260412/runs/gemma4-4b-pretrain/gemma4_4b_c4_hf_pretrain_2026-04-29-16-49/checkpoints/179999/items/ \
  log_config=false
