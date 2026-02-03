#!/bin/bash
# 用训练好的 SAC checkpoint 做纯推理（不连 Learner）
# 默认使用 checkpoints/last；可传参指定步数目录，如 200000

set -e
cd "$(dirname "$0")/../.."
ROOT="$(pwd)"
cd "$ROOT"

export LEROBOT_RL_ROLE=actor
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export AV_LOG_LEVEL=-8

if [ -n "$VENV" ]; then
  source "$VENV/bin/activate"
else
  [ -d "venv_gpu" ] && source venv_gpu/bin/activate
fi

sudo chmod 666 /dev/ttyACM* 2>/dev/null || true

CHECKPOINT="${1:-outputs/train/hil_online_policy_train/checkpoints/last}"
echo "=========================================="
echo "SAC 推理（不连 Learner）"
echo "=========================================="
echo "Checkpoint: $CHECKPOINT"
echo "配置: HIL-serl2/configs/policy_train.json"
echo "按 Ctrl+C 退出；可选按 L 遥操作、ESC 结束回合"
echo "=========================================="

python HIL-serl2/scripts/run_sac_inference.py \
  --config_path HIL-serl2/configs/policy_train.json \
  --checkpoint_dir "$CHECKPOINT"
