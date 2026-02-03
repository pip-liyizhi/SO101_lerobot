#!/bin/bash
# 可靠的ROS2 URDF可视化启动脚本（使用ros2 param set方法）

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "启动ROS2 URDF可视化（可靠方法）"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 读取URDF内容
ROBOT_DESCRIPTION=$(cat "$URDF_FILE")

echo "步骤1: 启动robot_state_publisher（使用默认参数）..."
# 先启动一个最小配置的robot_state_publisher
# 使用一个临时的最小URDF来启动节点
TEMP_URDF='<?xml version="1.0"?><robot name="temp"><link name="base_link"/></robot>'
ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$TEMP_URDF" &
RSP_PID=$!

# 等待节点启动
echo "等待节点启动..."
sleep 3

# 检查节点是否运行
if ! ros2 node list 2>/dev/null | grep -q robot_state_publisher; then
    echo "✗ robot_state_publisher启动失败"
    exit 1
fi

echo "✓ robot_state_publisher已启动 (PID: $RSP_PID)"
echo ""

echo "步骤2: 设置robot_description参数..."
# 使用ros2 param set来设置完整的URDF
# 将URDF内容写入临时文件，然后通过文件读取
TMP_FILE=$(mktemp)
echo "$ROBOT_DESCRIPTION" > "$TMP_FILE"

# 使用ros2 param set设置参数
ros2 param set /robot_state_publisher robot_description "$(cat "$TMP_FILE")" 2>&1

if [ $? -eq 0 ]; then
    echo "✓ robot_description参数设置成功"
    rm -f "$TMP_FILE"
else
    echo "✗ 参数设置失败，尝试备用方法..."
    rm -f "$TMP_FILE"
    
    # 备用方法：通过环境变量（如果支持）
    echo "尝试通过环境变量设置..."
    kill $RSP_PID 2>/dev/null
    wait $RSP_PID 2>/dev/null
    sleep 1
    
    # 这个方法可能不工作，但尝试一下
    export ROBOT_DESCRIPTION="$ROBOT_DESCRIPTION"
    ros2 run robot_state_publisher robot_state_publisher &
    RSP_PID=$!
    sleep 3
fi

echo ""
echo "步骤3: 检查tf数据..."
sleep 2
if ros2 topic list 2>/dev/null | grep -q "/tf_static"; then
    echo "✓ /tf_static话题存在"
    echo "  检查数据..."
    timeout 3 ros2 topic echo /tf_static --once 2>/dev/null | head -10 || echo "  等待数据发布..."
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
echo "3. 如果还是看不到："
echo "   - 检查 'RobotModel' 的 'Description Topic' 应该为空"
echo "   - 确保Fixed Frame是 'base_link'"
echo ""
echo "4. 操作提示："
echo "   - 鼠标左键拖动：旋转视角"
echo "   - 鼠标中键拖动：平移"
echo "   - 滚轮：缩放"
echo ""
echo "robot_state_publisher正在后台运行 (PID: $RSP_PID)"
echo "关闭RViz2后，robot_state_publisher会自动停止"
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
