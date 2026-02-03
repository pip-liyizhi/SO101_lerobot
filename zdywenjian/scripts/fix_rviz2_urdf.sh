#!/bin/bash
# 修复RViz2显示URDF的问题

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so100.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "修复RViz2 URDF显示"
echo "=========================================="

# 检查robot_state_publisher是否在运行
if ros2 node list 2>/dev/null | grep -q robot_state_publisher; then
    echo "✓ robot_state_publisher已在运行"
else
    echo "启动robot_state_publisher..."
    # 读取URDF内容
    ROBOT_DESCRIPTION=$(cat "$URDF_FILE")
    
    # 启动robot_state_publisher
    ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$ROBOT_DESCRIPTION" &
    RSP_PID=$!
    
    echo "等待robot_state_publisher启动..."
    sleep 3
    
    if ros2 node list 2>/dev/null | grep -q robot_state_publisher; then
        echo "✓ robot_state_publisher启动成功 (PID: $RSP_PID)"
    else
        echo "✗ robot_state_publisher启动失败"
        exit 1
    fi
fi

echo ""
echo "检查tf数据..."
sleep 1

# 检查tf_static话题
if ros2 topic list 2>/dev/null | grep -q "/tf_static"; then
    echo "✓ /tf_static话题存在"
    ros2 topic echo /tf_static --once 2>/dev/null | head -5 || echo "  等待tf数据发布..."
else
    echo "✗ /tf_static话题不存在"
fi

echo ""
echo "=========================================="
echo "RViz2设置说明："
echo "=========================================="
echo "1. 在RViz2左侧面板中，找到 'Global Options'"
echo "2. 将 'Fixed Frame' 从 'map' 改为 'base_link'"
echo "3. 点击 'Add' 按钮（或按 'a' 键）"
echo "4. 选择 'RobotModel' 并点击 'OK'"
echo "5. 如果还是看不到，尝试："
echo "   - 检查 'RobotModel' 的 'Description Topic' 是否为空（应该为空）"
echo "   - 或者设置为 '/robot_description'"
echo ""
echo "如果robot_state_publisher未运行，请在新终端运行："
echo "  source /opt/ros/jazzy/setup.bash"
echo "  ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:=\"\$(cat $URDF_FILE)\""
echo ""
