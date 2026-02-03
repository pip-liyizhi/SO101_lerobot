#!/bin/bash
# 采集“成功演示”数据，用于策略初始化 Demo Buffer（约 20–30 条）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 演示数据采集（仅成功轨迹）"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/env_config.json"
echo "请先在 env_config.json 中设置 dataset.repo_id 为 <your_hf_id>/so100_demos"
echo "=========================================="
echo "操作：用手柄控制机器人，仅录制成功回合，完成约 20 条。"
echo "=========================================="

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config.json \
  --mode record \
  --dataset.num_episodes_to_record 20
