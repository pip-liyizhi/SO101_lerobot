#!/bin/bash
# 从「原本」恢复 venv 中的 lerobot 为未修改状态（不保留 HIL-SERL/SO101 改动）
# 原本（原件）路径：HIL-serl2/教程与副本/lerobot-main/src/lerobot
# 在 lerobot_upstream_ws 下执行：./HIL-serl2/restore_lerobot_from_original.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ORIGINAL="$SCRIPT_DIR/教程与副本/lerobot-main/src/lerobot"
VENV_LEROBOT="$SCRIPT_DIR/../venv_gpu/lib/python3.12/site-packages/lerobot"

if [ ! -d "$ORIGINAL" ]; then
    echo "错误: 未找到原本目录 $ORIGINAL"
    exit 1
fi
if [ ! -d "$VENV_LEROBOT" ]; then
    echo "错误: 未找到 venv lerobot: $VENV_LEROBOT"
    exit 1
fi

echo "从原本恢复 venv lerobot（教程与副本/lerobot-main）..."
cp "$ORIGINAL/envs/configs.py" "$VENV_LEROBOT/envs/configs.py"
echo "  已恢复: envs/configs.py"
cp "$ORIGINAL/processor/hil_processor.py" "$VENV_LEROBOT/processor/hil_processor.py"
echo "  已恢复: processor/hil_processor.py"
cp "$ORIGINAL/rl/gym_manipulator.py" "$VENV_LEROBOT/rl/gym_manipulator.py"
echo "  已恢复: rl/gym_manipulator.py"
# 注意：原本为 so_follower，venv 为 so100_follower，包结构不同，不自动覆盖；若需恢复 kinematic 请手动对比 教程与副本/lerobot-main/src/lerobot/robots/so_follower/
echo "  未恢复: robots/so100_follower/robot_kinematic_processor.py（原本为 so_follower，路径不一致）"
echo "完成。venv 中 lerobot 已恢复为原本状态（envs/processor/rl）；需要 HIL-SERL 改动时请执行 ./HIL-serl2/apply_patches.sh"