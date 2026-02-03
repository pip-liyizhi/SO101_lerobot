#!/bin/bash
# HIL-serl2 训练启动脚本（使用9个数据集）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 训练启动"
echo "=========================================="
echo "任务: 将番茄放到蓝色杯子里"
echo "数据集: 9个数据集（round_001 到 round_009）"
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "=========================================="
echo ""
echo "注意："
echo "  - 需要先启动 Learner（终端1）"
echo "  - 然后启动 Actor（终端2）"
echo "  - 使用 Leader 臂进行人类干预"
echo ""

# 检查配置文件
if [ ! -f "HIL-serl2/configs/train_config_hilserl.json" ]; then
    echo "✗ 配置文件不存在"
    exit 1
fi

echo "✓ 配置文件存在"
echo ""
echo "请按照以下步骤操作："
echo ""
echo "1. 在终端1运行: ./HIL-serl2/scripts/start_learner.sh"
echo "2. 在终端2运行: ./HIL-serl2/scripts/start_actor.sh"
echo ""
echo "=========================================="
