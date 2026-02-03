#!/bin/bash
# ACT 训练恢复脚本
# 从最新检查点（040000）继续训练到80,000步

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 训练配置
OUTPUT_DIR="outputs/train/act_straighten_cup_11rounds_80k_20260126_120830"
CHECKPOINT_PATH="${OUTPUT_DIR}/checkpoints/040000/pretrained_model"
CONFIG_PATH="${CHECKPOINT_PATH}/train_config.json"
LOG_DIR=outputs/train_logs
mkdir -p "$LOG_DIR"

echo "=========================================="
echo "ACT 训练恢复"
echo "=========================================="
echo "从检查点恢复训练：040000 (40,000步)"
echo "目标步数：80,000步"
echo "剩余步数：40,000步"
echo "检查点路径：${CHECKPOINT_PATH}"
echo "配置文件：${CONFIG_PATH}"
echo "=========================================="
echo ""

# 检查检查点和配置文件是否存在
if [ ! -d "${CHECKPOINT_PATH}" ]; then
    echo "❌ 错误：检查点不存在：${CHECKPOINT_PATH}"
    exit 1
fi

if [ ! -f "${CONFIG_PATH}" ]; then
    echo "❌ 错误：配置文件不存在：${CONFIG_PATH}"
    exit 1
fi

echo "✓ 检查点和配置文件存在，开始恢复训练..."
echo ""

HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --config_path="${CONFIG_PATH}" \
  --resume=true \
  --output_dir="${OUTPUT_DIR}" \
  --steps=80000 \
  2>&1 | tee -a "${LOG_DIR}/act_straighten_cup_11rounds_80k_resume_$(date +%Y%m%d_%H%M%S).log"
