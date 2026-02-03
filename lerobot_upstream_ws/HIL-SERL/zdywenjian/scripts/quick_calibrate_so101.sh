#!/bin/bash
# SO101 快速校准脚本
# 自动查找端口并生成校准命令

set -e

cd "$(dirname "$0")/.."
source venv/bin/activate

echo "=========================================="
echo "SO101 快速校准助手"
echo "=========================================="

# 查找端口
echo ""
echo "查找串口设备..."
PORTS=$(python3 -c "
import glob
ports = sorted(set(glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')))
print(' '.join(ports))
")

if [ -z "$PORTS" ]; then
    echo "✗ 未找到串口设备"
    exit 1
fi

PORTS_ARRAY=($PORTS)
NUM_PORTS=${#PORTS_ARRAY[@]}

echo "找到 $NUM_PORTS 个端口:"
for i in "${!PORTS_ARRAY[@]}"; do
    echo "  $((i+1)). ${PORTS_ARRAY[$i]}"
done

echo ""
echo "=========================================="
echo "校准命令"
echo "=========================================="

if [ $NUM_PORTS -ge 2 ]; then
    FOLLOWER_PORT=${PORTS_ARRAY[0]}
    LEADER_PORT=${PORTS_ARRAY[1]}
    
    echo ""
    echo "假设配置:"
    echo "  Follower: $FOLLOWER_PORT"
    echo "  Leader: $LEADER_PORT"
    echo ""
    echo "如果不正确，请手动修改端口号"
    echo ""
    echo "1. 校准 Follower:"
    echo "   lerobot-calibrate \\"
    echo "     --robot.type=so101_follower \\"
    echo "     --robot.port=$FOLLOWER_PORT \\"
    echo "     --robot.id=my_so101_follower"
    echo ""
    echo "2. 校准 Leader:"
    echo "   lerobot-calibrate \\"
    echo "     --teleop.type=so101_leader \\"
    echo "     --teleop.port=$LEADER_PORT \\"
    echo "     --teleop.id=my_so101_leader"
    echo ""
    echo "3. 测试遥操作:"
    echo "   lerobot-teleoperate \\"
    echo "     --robot.type=so101_follower \\"
    echo "     --robot.port=$FOLLOWER_PORT \\"
    echo "     --robot.id=my_so101_follower \\"
    echo "     --teleop.type=so101_leader \\"
    echo "     --teleop.port=$LEADER_PORT \\"
    echo "     --teleop.id=my_so101_leader"
    
    # 询问是否自动执行
    echo ""
    read -p "是否现在执行校准? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo ""
        echo "校准 Follower..."
        lerobot-calibrate \
            --robot.type=so101_follower \
            --robot.port=$FOLLOWER_PORT \
            --robot.id=my_so101_follower
        
        echo ""
        echo "校准 Leader..."
        lerobot-calibrate \
            --teleop.type=so101_leader \
            --teleop.port=$LEADER_PORT \
            --teleop.id=my_so101_leader
        
        echo ""
        echo "✓ 校准完成！"
    fi
elif [ $NUM_PORTS -eq 1 ]; then
    PORT=${PORTS_ARRAY[0]}
    echo ""
    echo "只找到 1 个端口: $PORT"
    echo "可能只有一个 arm 连接了"
    echo ""
    echo "校准命令:"
    echo "   lerobot-calibrate \\"
    echo "     --robot.type=so101_follower \\"
    echo "     --robot.port=$PORT \\"
    echo "     --robot.id=my_so101_follower"
else
    echo "未找到端口"
    exit 1
fi

echo ""
