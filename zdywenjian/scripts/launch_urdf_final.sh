#!/bin/bash
# 最终版本的ROS2 URDF可视化启动脚本

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

# 设置ROS2环境
source /opt/ros/jazzy/setup.bash

echo "=========================================="
echo "启动ROS2 URDF可视化（最终方法）"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""

# 方法：使用两个终端，一个运行robot_state_publisher，一个运行rviz2
echo "请按照以下步骤操作："
echo ""
echo "方法1（推荐）：使用两个终端"
echo "----------------------------------------"
echo "终端1 - 运行以下命令："
echo "  source /opt/ros/jazzy/setup.bash"
echo "  ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:=\"\$(cat $URDF_FILE | tr '\n' ' ')\""
echo ""
echo "终端2 - 运行以下命令："
echo "  source /opt/ros/jazzy/setup.bash"
echo "  rviz2"
echo ""
echo "然后在RViz2中："
echo "  1. 设置 Fixed Frame 为 'base_link'"
echo "  2. 添加 RobotModel 显示"
echo ""
echo "----------------------------------------"
echo ""
echo "方法2：使用urdf-viz（更简单，无需ROS2）"
echo "  cd /home/leaprobotics002/project"
echo "  ./urdf-viz <URDF文件路径>"
echo "  或运行归档脚本: zdywenjian/scripts/最简单的方法_查看URDF.sh"
echo ""

# 尝试自动启动（如果可能）
read -p "是否尝试自动启动？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "正在启动robot_state_publisher..."
    # 使用单行URDF（移除换行符）
    URDF_ONELINE=$(cat "$URDF_FILE" | tr '\n' ' ' | sed 's/  */ /g')
    
    # 启动robot_state_publisher
    ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description:="$URDF_ONELINE" &
    RSP_PID=$!
    
    sleep 3
    
    if ros2 node list 2>/dev/null | grep -q robot_state_publisher; then
        echo "✓ robot_state_publisher已启动 (PID: $RSP_PID)"
        echo ""
        echo "正在启动RViz2..."
        rviz2
        
        # 清理
        echo ""
        echo "正在停止robot_state_publisher..."
        kill $RSP_PID 2>/dev/null
    else
        echo "✗ 自动启动失败，请使用方法1手动启动"
    fi
fi
