#!/bin/bash
# URDF可视化工具启动脚本

PROJECT_ROOT="/home/leaprobotics002/project"
URDF_FILE="${1:-$PROJECT_ROOT/lerobot_upstream_ws/HIL-SERL/assets/so100.urdf}"
URDF_VIZ_PATH="$PROJECT_ROOT/urdf-viz"

if [ ! -f "$URDF_VIZ_PATH" ]; then
    echo "错误: urdf-viz未找到，请先安装"
    exit 1
fi

if [ ! -f "$URDF_FILE" ]; then
    echo "错误: URDF文件不存在: $URDF_FILE"
    echo "用法: $0 [urdf文件路径]"
    exit 1
fi

echo "正在启动URDF可视化工具..."
echo "URDF文件: $URDF_FILE"
echo ""
echo "提示:"
echo "  - 使用鼠标拖动旋转视角"
echo "  - 使用滚轮缩放"
echo "  - 右键拖动平移"
echo "  - 按ESC或关闭窗口退出"
echo ""

cd "$PROJECT_ROOT"
"$URDF_VIZ_PATH" "$URDF_FILE"
