#!/bin/bash
# 采集“正负样本”数据，用于训练奖励模型（Success/Failure 约 1:1，50–100 条）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 奖励数据采集（正负样本）"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/env_config.json"
echo "请先在 env_config.json 中设置 dataset.repo_id 为 <your_hf_id>/so100_reward_data"
echo "=========================================="
echo "操作：用手柄控制机器人，成功按 Success 键，失败按 Failure 键。建议 50–100 条，正负约 1:1。"
echo "=========================================="

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config.json \
  --mode record \
  --dataset.num_episodes_to_record 100
