#!/bin/bash
# 训练奖励模型（Reward Classifier），用于 HIL-serl2 自动判成功/失败

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

echo "=========================================="
echo "HIL-serl2 奖励模型训练"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/reward_classifier.json"
echo "请先在 reward_classifier.json 中设置 dataset.repo_id 为奖励数据（如 username/so100_reward_data）"
echo "=========================================="

lerobot-train --config_path HIL-serl2/configs/reward_classifier.json
