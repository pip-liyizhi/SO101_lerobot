#!/bin/bash
# 最简单的ROS2 URDF可视化方法

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "启动ROS2 URDF可视化（简化方法）"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 读取URDF内容
ROBOT_DESCRIPTION=$(cat "$URDF_FILE")

# 创建临时参数文件
TMP_PARAM_FILE=$(mktemp)
echo "$ROBOT_DESCRIPTION" > "$TMP_PARAM_FILE"

echo "步骤1: 启动robot_state_publisher..."
# 使用ros2 run并通过参数文件传递
ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$(cat "$TMP_PARAM_FILE")" &
RSP_PID=$!

sleep 3

# 检查是否启动成功
if ros2 node list 2>/dev/null | grep -q robot_state_publisher; then
    echo "✓ robot_state_publisher已启动 (PID: $RSP_PID)"
else
    echo "✗ robot_state_publisher启动失败"
    rm -f "$TMP_PARAM_FILE"
    exit 1
fi

# 清理临时文件
rm -f "$TMP_PARAM_FILE"

echo ""
echo "步骤2: 检查tf数据..."
sleep 1
if ros2 topic list 2>/dev/null | grep -q "/tf_static"; then
    echo "✓ /tf_static话题存在"
fi

echo ""
echo "=========================================="
echo "RViz2设置步骤："
echo "=========================================="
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

# 启动rviz2
echo "正在启动RViz2..."
rviz2

# 清理
echo ""
echo "正在停止robot_state_publisher..."
kill $RSP_PID 2>/dev/null
wait $RSP_PID 2>/dev/null
echo "已退出"
