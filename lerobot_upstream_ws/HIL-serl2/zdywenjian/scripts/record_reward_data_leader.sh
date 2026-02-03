#!/bin/bash
# 同构臂（主从臂）采集“正负样本”，用于训练奖励模型（Success/Failure 约 1:1，50–100 条）
# 不用手柄：主臂控制从臂，键盘 S=成功、ESC=失败

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 奖励数据采集（同构臂/主从臂）"
echo "=========================================="
echo "配置: HIL-serl2/configs/env_config_record.json"
echo "操作：主臂控制从臂，成功按 S，失败按 ESC。建议 50–100 条，正负约 1:1。"
echo "=========================================="

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config_record.json \
  --mode record \
  --dataset.repo_id "${1:-local/so100_reward_data}" \
  --dataset.num_episodes_to_record "${2:-100}"
