#!/bin/bash
# 使用 policy_train.json 启动 HIL-SERL Learner（SO-100 + gamepad）

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-SERL Learner (policy_train.json)"
echo "=========================================="
echo "配置: HIL-SERL/configs/policy_train.json"
echo "请确保 dataset.repo_id 与 reward_classifier.pretrained_path 已填写"
echo "=========================================="

python -m lerobot.rl.learner --config_path HIL-SERL/configs/policy_train.json
