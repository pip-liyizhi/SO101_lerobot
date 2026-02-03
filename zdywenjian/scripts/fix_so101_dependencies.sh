#!/bin/bash
# SO101 依赖修复脚本
# 安装 SO101 平台所需的所有依赖

set -e

echo "=========================================="
echo "安装 SO101 平台依赖"
echo "=========================================="

cd "$(dirname "$0")/.."

# 激活虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "错误: 虚拟环境不存在"
    exit 1
fi

echo ""
echo "安装 Feetech 电机驱动支持..."
pip install "lerobot[feetech]" -q

echo ""
echo "验证安装..."
python3 -c "
import scservo_sdk
print('✓ scservo_sdk 已安装')

from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
print('✓ SO101 Follower 模块可用')

from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig
print('✓ SO101 Leader 模块可用')
"

echo ""
echo "=========================================="
echo "依赖安装完成！"
echo "=========================================="
echo ""
echo "现在可以运行校准命令:"
echo "  lerobot-calibrate --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=my_so101_follower"
echo ""
