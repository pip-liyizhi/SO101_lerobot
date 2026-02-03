#!/bin/bash
# 采集 60 条奖励数据（40 条成功 + 20 条失败），用于奖励模型前置训练。
# 每次运行自动往后排：local/so100_reward_data_60ep_1, _2, _3 ...
# 运行前请先执行: ./HIL-serl2/apply_patches.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$(cd "$SCRIPT_DIR/../.." && pwd)"
CONFIG="$SCRIPT_DIR/../configs/env_config_record_60ep.json"
ROOT="${HOME}/.cache/huggingface/lerobot/local"
BASE="so100_reward_data_60ep"

# 已有目录 so100_reward_data_60ep_1, _2, _3 ... 取最大号+1
MAX=0
for d in "$ROOT"/${BASE}_*; do
  [ -d "$d" ] || continue
  n=$(basename "$d" | sed "s/^${BASE}_//")
  if [ -n "$n" ] && [ "$n" -eq "$n" ] 2>/dev/null; then
    [ "$n" -gt "$MAX" ] && MAX=$n
  fi
done
NEXT=$((MAX + 1))
REPO_ID="local/${BASE}_${NEXT}"

echo "=============================================="
echo "  采集 60 条奖励数据（40 成功 + 20 失败）"
echo "  数据集: $REPO_ID （第 ${NEXT} 次）"
echo "  命令行会播报: 第 X/60 轮"
echo "  成功: 按 S  |  失败: 按 ESC"
echo "=============================================="
echo ""

cd "$WS"
source venv_gpu/bin/activate
python -m lerobot.rl.gym_manipulator \
  --config_path "$CONFIG" \
  --mode record \
  --dataset.repo_id "$REPO_ID" \
  --dataset.num_episodes_to_record 60
