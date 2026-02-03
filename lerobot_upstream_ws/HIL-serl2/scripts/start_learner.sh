#!/bin/bash
# HIL-serl2 Learner 启动脚本

# 设置离线模式（避免网络检查）
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "启动 HIL-serl2 Learner"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "任务: 将番茄放到蓝色杯子里"
echo "数据集: 9个数据集合并（62,368 帧, 187 回合）"
echo "=========================================="

# 使用 Python 包装脚本运行（确保模块在配置解析前导入）
python HIL-serl2/scripts/run_learner.py
