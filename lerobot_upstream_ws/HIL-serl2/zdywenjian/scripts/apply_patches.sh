#!/bin/bash
# 将 HIL-serl2/lerobot_patches 中的文件同步到 venv_gpu 中的 lerobot 包
# 在 lerobot_upstream_ws 下执行：./HIL-serl2/apply_patches.sh

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PATCHES="$SCRIPT_DIR/lerobot_patches"
VENV_LEROBOT="$WS_ROOT/venv_gpu/lib/python3.12/site-packages/lerobot"

if [ ! -d "$PATCHES" ]; then
    echo "错误: 未找到 $PATCHES"
    exit 1
fi
if [ ! -d "$VENV_LEROBOT" ]; then
    echo "错误: 未找到 venv lerobot: $VENV_LEROBOT"
    exit 1
fi

echo "将 HIL-serl2/lerobot_patches 同步到 venv lerobot..."
for rel in configs/train.py envs/configs.py processor/hil_processor.py robots/so100_follower/robot_kinematic_processor.py rl/gym_manipulator.py rl/actor.py datasets/lerobot_dataset.py cameras/opencv/camera_opencv.py policies/sac/reward_model/modeling_classifier.py; do
    src="$PATCHES/$rel"
    dst="$VENV_LEROBOT/$rel"
    if [ -f "$src" ]; then
        mkdir -p "$(dirname "$dst")"
        cp "$src" "$dst"
        echo "  已同步: $rel"
    else
        echo "  跳过(不存在): $rel"
    fi
done
echo "完成。"
