#!/usr/bin/env bash
# 立即启动 Diffusion Policy 训练（9 轮合并数据），目标：2 小时内看到数据加载完毕、模型开始跑
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEROBOT_WS="$(cd "${SCRIPT_DIR}/../../lerobot_upstream_ws" && pwd)"
AGGREGATED_ROOT="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion/diffusion_aggregated_9rounds"
OUTPUT_BASE="${SCRIPT_DIR}/output"
LOG_DIR="${SCRIPT_DIR}/logs"
RUN_ID=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="${OUTPUT_BASE}/diffusion_9rounds_${RUN_ID}"
LOG_FILE="${LOG_DIR}/diffusion_9rounds_${RUN_ID}.log"

mkdir -p "${OUTPUT_BASE}" "${LOG_DIR}"

if [[ ! -d "${AGGREGATED_ROOT}" ]]; then
  echo "错误: 未找到合并数据集 ${AGGREGATED_ROOT}，请先运行 ./merge_9rounds_and_train.sh"
  exit 1
fi

source "${LEROBOT_WS}/venv_gpu/bin/activate"
cd "${LEROBOT_WS}"

echo "=========================================="
echo "Diffusion Policy 训练（9 轮合并数据）"
echo "=========================================="
echo "  数据集: ${AGGREGATED_ROOT}"
echo "  输出: ${OUTPUT_DIR}"
echo "  日志: ${LOG_FILE}"
echo "  batch_size=16 便于尽快看到首步"
echo "=========================================="

# batch_size=16 便于首步更快出现；num_workers=4 平衡加载速度
HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --dataset.repo_id=seeedstudio123/diffusion_aggregated_9rounds \
  --dataset.root="${AGGREGATED_ROOT}" \
  --dataset.video_backend=pyav \
  --policy.type=diffusion \
  --policy.device=cuda \
  --policy.push_to_hub=false \
  --output_dir="${OUTPUT_DIR}" \
  --job_name=diffusion_9rounds \
  --steps=50000 \
  --batch_size=16 \
  --num_workers=4 \
  --wandb.enable=false \
  2>&1 | tee "${LOG_FILE}"

echo "训练结束。日志: ${LOG_FILE}"
