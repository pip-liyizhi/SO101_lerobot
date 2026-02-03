#!/usr/bin/env bash
# Diffusion Policy 训练脚本（与 lerobot/act/train_act.sh 同风格，使用 LeRobot 官方 diffusion 策略）
# 使用前：在 lerobot_upstream_ws 下已安装 lerobot（venv_gpu），并设置 DATASET_REPO_ID

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEROBOT_WS="$(cd "${SCRIPT_DIR}/../../lerobot_upstream_ws" && pwd)"
OUTPUT_BASE="${SCRIPT_DIR}/output"
OUTPUT_DIR="${OUTPUT_DIR:-${OUTPUT_BASE}}"
JOB_NAME="${JOB_NAME:-diffusion_so101}"
STEPS="${STEPS:-50000}"
BATCH_SIZE="${BATCH_SIZE:-32}"
DEVICE="${DEVICE:-cuda}"
WANDB="${WANDB:-false}"

# 数据集：与 ACT 共用同一格式（observation.images.*, observation.state, action）
if [[ -z "${DATASET_REPO_ID:-}" ]]; then
  echo "错误: 请设置 DATASET_REPO_ID（例如 seeedstudio123/task_xxx 或 \$HF_USER/so101_test）"
  echo "示例: export DATASET_REPO_ID=seeedstudio123/task_Straighten_the_blue_cup_11rounds_clean"
  exit 1
fi

if [[ ! -d "${LEROBOT_WS}" ]]; then
  echo "错误: 未找到 lerobot 工作空间: ${LEROBOT_WS}"
  exit 1
fi

source "${LEROBOT_WS}/venv_gpu/bin/activate"
mkdir -p "${OUTPUT_DIR}"

if [[ "${WANDB}" == "true" ]]; then
  WANDB_FLAG="--report_to=wandb"
else
  WANDB_FLAG="--report_to=none"
fi

echo "=========================================="
echo "Diffusion Policy 训练"
echo "=========================================="
echo "  数据集: ${DATASET_REPO_ID}"
echo "  输出目录: ${OUTPUT_DIR}"
echo "  任务名: ${JOB_NAME}"
echo "  步数: ${STEPS}"
echo "  batch_size: ${BATCH_SIZE}"
echo "=========================================="

# 使用与 ACT 相同的增强训练入口（支持 diffusion policy type）
cd "${LEROBOT_WS}"
HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --dataset.repo_id="${DATASET_REPO_ID}" \
  --dataset.video_backend=pyav \
  --policy.type=diffusion \
  --policy.device="${DEVICE}" \
  --policy.push_to_hub=false \
  --output_dir="${OUTPUT_DIR}" \
  --job_name="${JOB_NAME}" \
  --steps="${STEPS}" \
  --batch_size="${BATCH_SIZE}" \
  ${WANDB_FLAG} \
  "$@"
