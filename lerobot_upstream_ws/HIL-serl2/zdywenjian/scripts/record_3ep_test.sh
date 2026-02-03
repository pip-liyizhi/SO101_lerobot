#!/bin/bash
# 采集 3 条奖励数据，用于测试「采完能否拿来训练」。
# 每次运行自动往后排：local/so100_reward_data_test3_1, _2, _3 ...
# 运行前请先执行: ./HIL-serl2/apply_patches.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$(cd "$SCRIPT_DIR/../.." && pwd)"
CONFIG="$SCRIPT_DIR/../configs/env_config_record_60ep.json"
ROOT="${HOME}/.cache/huggingface/lerobot/local"
BASE="so100_reward_data_test3"

# 已有目录 so100_reward_data_test3_1, _2, _3 ... 取最大号+1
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
echo "  采集 3 条测试数据"
echo "  数据集: $REPO_ID （第 ${NEXT} 次）"
echo "  播报: 第 X/3 轮 | 成功: S | 失败: ESC"
echo "=============================================="
echo ""

cd "$WS"
source venv_gpu/bin/activate
python -m lerobot.rl.gym_manipulator \
  --config_path "$CONFIG" \
  --mode record \
  --dataset.repo_id "$REPO_ID" \
  --dataset.num_episodes_to_record 3
