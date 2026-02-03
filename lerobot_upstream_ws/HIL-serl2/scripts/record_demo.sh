#!/bin/bash
# HIL-serl2 演示数据采集脚本

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 演示数据采集"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/env_config_record.json"
echo "=========================================="
echo ""
echo "操作提示："
echo "  - 使用 Leader 臂控制 Follower 臂完成任务"
echo "  - 按 's' 标记成功，'ESC' 标记失败"
echo "  - 完成 15 个成功回合"
echo "=========================================="

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config_record.json
