#!/usr/bin/env bash
set -euo pipefail

WORKSPACE="/home/leaprobotics002/project/lerobot_upstream_ws"
OUTPUT_DIR="/home/leaprobotics002/project/lerobot/act/output"
JOB_NAME="${JOB_NAME:-act_so101}"
STEPS="${STEPS:-300000}"
DEVICE="${DEVICE:-cuda}"
WANDB="${WANDB:-false}"

if [[ -z "${DATASET_REPO_ID:-}" ]]; then
  echo "错误: 请设置 DATASET_REPO_ID（例如 seeedstudio123/test 或 \$HF_USER/so101_test）"
  exit 1
fi

source "${WORKSPACE}/venv_gpu/bin/activate"

mkdir -p "${OUTPUT_DIR}"

if [[ "${WANDB}" == "true" ]]; then
  WANDB_FLAG="--wandb.enable=true"
else
  WANDB_FLAG="--wandb.enable=false"
fi

lerobot-train \
  --dataset.repo_id="${DATASET_REPO_ID}" \
  --policy.type=act \
  --output_dir="${OUTPUT_DIR}" \
  --job_name="${JOB_NAME}" \
  --policy.device="${DEVICE}" \
  ${WANDB_FLAG} \
  --policy.push_to_hub=false \
  --steps="${STEPS}"
