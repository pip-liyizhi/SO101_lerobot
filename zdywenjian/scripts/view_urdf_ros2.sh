#!/bin/bash
# 使用ROS2可视化URDF文件

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so100.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    echo "用法: $0 [urdf文件路径]"
    exit 1
fi

echo "=========================================="
echo "ROS2 URDF可视化工具"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

# 读取URDF文件内容
ROBOT_DESCRIPTION=$(cat "$URDF_FILE")

echo "正在启动robot_state_publisher和rviz2..."
echo "提示: 在RViz2中，添加RobotModel显示来查看URDF"
echo ""

# 启动robot_state_publisher（在一个终端中）
gnome-terminal -- bash -c "source /opt/ros/jazzy/setup.bash; ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:='$ROBOT_DESCRIPTION'; exec bash" 2>/dev/null || \
xterm -e "source /opt/ros/jazzy/setup.bash; ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:='$ROBOT_DESCRIPTION'" 2>/dev/null || \
{
    echo "在后台启动robot_state_publisher..."
    ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$ROBOT_DESCRIPTION" &
    RSP_PID=$!
    sleep 2
}

# 启动rviz2
echo "启动RViz2..."
echo "在RViz2中："
echo "  1. 点击 'Add' 按钮"
echo "  2. 选择 'RobotModel'"
echo "  3. 点击 'OK'"
echo "  4. 使用鼠标拖动、滚轮缩放来查看机器人"
echo ""

rviz2

# 清理（如果在前台运行）
if [ -n "$RSP_PID" ]; then
    echo "正在停止robot_state_publisher..."
    kill $RSP_PID 2>/dev/null
fi
