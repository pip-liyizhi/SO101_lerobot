#!/usr/bin/env bash
# 从 checkpoint 接着训 Diffusion Policy（9 轮合并数据）
# 用法：先设置 CHECKPOINT_DIR 为含 pretrained_model/train_config.json 的目录，再运行本脚本
# 示例：export CHECKPOINT_DIR="/path/to/output/checkpoints/001000" && ./resume_diffusion_train.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEROBOT_WS="$(cd "${SCRIPT_DIR}/../../lerobot_upstream_ws" && pwd)"
AGGREGATED_ROOT="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion/diffusion_aggregated_9rounds"
LOG_DIR="${SCRIPT_DIR}/logs"
RUN_ID=$(date +%Y%m%d_%H%M%S)
LOG_FILE="${LOG_DIR}/resume_diffusion_${RUN_ID}.log"

# CHECKPOINT_DIR 应为某一步的 checkpoint 目录，例如 .../checkpoints/001000（其下含 pretrained_model/、training_state/）
CHECKPOINT_DIR="${CHECKPOINT_DIR:-}"
CONFIG_PATH="${CHECKPOINT_DIR}/pretrained_model/train_config.json"

if [[ -z "${CHECKPOINT_DIR}" ]]; then
  echo "错误: 请设置 CHECKPOINT_DIR（指向某步 checkpoint 目录，如 .../checkpoints/001000）"
  echo "示例: export CHECKPOINT_DIR=\"/path/to/output/checkpoints/001000\" && ./resume_diffusion_train.sh"
  exit 1
fi

if [[ ! -f "${CONFIG_PATH}" ]]; then
  echo "错误: 未找到 ${CONFIG_PATH}"
  echo "请确认 CHECKPOINT_DIR 下存在 pretrained_model/train_config.json"
  exit 1
fi

# output_dir 应为该 checkpoint 所在的 run 目录（即 checkpoints 的上一级）
OUTPUT_DIR="$(cd "${CHECKPOINT_DIR}/../.." && pwd)"
mkdir -p "${LOG_DIR}"
source "${LEROBOT_WS}/venv_gpu/bin/activate"
cd "${LEROBOT_WS}"

echo "=========================================="
echo "从 checkpoint 接着训 Diffusion Policy"
echo "=========================================="
echo "  config_path: ${CONFIG_PATH}"
echo "  output_dir:  ${OUTPUT_DIR}"
echo "  数据集:      ${AGGREGATED_ROOT}"
echo "  日志:        ${LOG_FILE}"
echo "=========================================="

# resume 时由 config_path 加载完整配置；仅覆盖 dataset.root 确保数据路径正确
HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --config_path="${CONFIG_PATH}" \
  --resume=true \
  --dataset.root="${AGGREGATED_ROOT}" \
  --wandb.enable=false \
  2>&1 | tee "${LOG_FILE}"

echo "训练结束。日志: ${LOG_FILE}"
