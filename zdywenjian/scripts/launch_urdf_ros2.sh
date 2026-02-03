#!/bin/bash
# 使用ROS2启动URDF可视化（最简单的方法）

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so100.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "启动ROS2 URDF可视化"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 读取URDF内容
ROBOT_DESCRIPTION=$(cat "$URDF_FILE")

# 启动robot_state_publisher（后台运行）
echo "启动robot_state_publisher..."
ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$ROBOT_DESCRIPTION" &
RSP_PID=$!

# 等待一下让robot_state_publisher启动
sleep 2

echo "启动RViz2..."
echo ""
echo "在RViz2中："
echo "  1. 点击左侧 'Add' 按钮（或按 'a' 键）"
echo "  2. 在 'By display type' 标签页中选择 'RobotModel'"
echo "  3. 点击 'OK'"
echo "  4. 如果看不到机器人，点击 'Fixed Frame' 下拉菜单，选择 'base_link'"
echo ""
echo "操作提示："
echo "  - 鼠标左键拖动：旋转视角"
echo "  - 鼠标中键拖动：平移"
echo "  - 滚轮：缩放"
echo "  - 按 'q' 或关闭窗口退出"
echo ""

# 启动rviz2
rviz2

# 清理：当rviz2关闭时，停止robot_state_publisher
echo ""
echo "正在停止robot_state_publisher..."
kill $RSP_PID 2>/dev/null
wait $RSP_PID 2>/dev/null

echo "已退出"
