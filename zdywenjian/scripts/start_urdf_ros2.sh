#!/bin/bash
# 正确启动ROS2 URDF可视化的脚本（使用launch文件）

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

# 使用launch文件启动
echo "使用launch文件启动robot_state_publisher和rviz2..."
echo ""
echo "RViz2设置步骤："
echo "1. 在RViz2左侧面板的 'Global Options' 中："
echo "   - 将 'Fixed Frame' 从 'map' 改为 'base_link'"
echo ""
echo "2. 添加RobotModel显示："
echo "   - 点击 'Add' 按钮（或按 'a' 键）"
echo "   - 选择 'RobotModel'"
echo "   - 点击 'OK'"
echo ""
echo "3. 操作提示："
echo "   - 鼠标左键拖动：旋转视角"
echo "   - 鼠标中键拖动：平移"
echo "   - 滚轮：缩放"
echo ""

# 使用launch文件启动（通过python直接运行）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$SCRIPT_DIR/view_urdf_ros2_launch.py" urdf_file:="$URDF_FILE"
