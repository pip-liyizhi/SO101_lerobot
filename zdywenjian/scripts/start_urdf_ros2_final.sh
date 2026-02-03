#!/bin/bash
# 最终版本的ROS2 URDF可视化启动脚本（使用launch文件）

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "启动ROS2 URDF可视化（使用launch文件）"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 清理旧的进程
pkill -f robot_state_publisher 2>/dev/null
pkill -f rviz2 2>/dev/null
sleep 1

echo "使用launch文件启动..."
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

# 使用ros2 launch启动（在脚本所在目录执行，urdf_viewer_launch.py 已归档至此）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
ros2 launch urdf_viewer_launch.py urdf_file:="$URDF_FILE"
