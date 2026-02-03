#!/bin/bash
# 最简单可靠的方法：使用urdf-viz

URDF_FILE="${1:-/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf}"

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    exit 1
fi

echo "=========================================="
echo "使用urdf-viz查看URDF（最简单的方法）"
echo "=========================================="
echo "URDF文件: $URDF_FILE"
echo ""
echo "操作提示："
echo "  - 鼠标拖动：旋转视角"
echo "  - 滚轮：缩放"
echo "  - 右键拖动：平移"
echo "  - ESC或关闭窗口：退出"
echo ""

# urdf-viz 仍在项目根目录
PROJECT_ROOT="/home/leaprobotics002/project"
cd "$PROJECT_ROOT"
./urdf-viz "$URDF_FILE"
