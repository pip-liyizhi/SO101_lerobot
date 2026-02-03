#!/bin/bash
# 使用 policy_train.json 启动 HIL-SERL Actor（SO-100 + gamepad）

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-SERL Actor (policy_train.json)"
echo "=========================================="
echo "配置: HIL-SERL/configs/policy_train.json"
echo "人类干预：按手柄 Intervention 键（或键盘 Space）接管，再按交还控制。"
echo "=========================================="

python -m lerobot.rl.actor --config_path HIL-SERL/configs/policy_train.json
