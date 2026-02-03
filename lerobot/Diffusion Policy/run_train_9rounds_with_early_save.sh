#!/usr/bin/env bash
# 启动 Diffusion Policy 训练（9 轮合并数据），并每 5000 步保存一次，便于之后用 resume 接着训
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
source "${LEROBOT_WS}/venv_gpu/bin/activate"
cd "${LEROBOT_WS}"

if [[ ! -d "${AGGREGATED_ROOT}" ]]; then
  echo "错误: 未找到合并数据集 ${AGGREGATED_ROOT}，请先运行 ./merge_9rounds_and_train.sh"
  exit 1
fi

echo "=========================================="
echo "Diffusion Policy 训练（每 5000 步保存，便于 resume）"
echo "=========================================="
echo "  输出: ${OUTPUT_DIR}"
echo "  日志: ${LOG_FILE}"
echo "  save_freq=5000（之后可从 checkpoints/005000 等 resume）"
echo "=========================================="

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
  --save_freq=5000 \
  --wandb.enable=false \
  2>&1 | tee "${LOG_FILE}"

echo "训练结束。从 checkpoint 接着训示例："
echo "  export CHECKPOINT_DIR=\"${OUTPUT_DIR}/checkpoints/005000\""
echo "  ./resume_diffusion_train.sh"
