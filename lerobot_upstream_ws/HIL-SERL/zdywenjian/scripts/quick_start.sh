#!/bin/bash
# LeRobot 快速启动脚本
# 用于快速验证环境和运行示例

set -e

echo "=========================================="
echo "LeRobot 快速启动脚本"
echo "=========================================="

# 检查是否在正确的目录
if [ ! -f "setup_env.sh" ]; then
    echo "错误: 请在 lerobot 目录下运行此脚本"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "错误: 虚拟环境不存在，请先运行 ./setup_env.sh"
    exit 1
fi

# 激活虚拟环境
source venv/bin/activate

# 检查 LeRobot 安装
echo "检查 LeRobot 安装..."
python3 -c "import lerobot; print('✓ LeRobot 已安装')" || {
    echo "✗ LeRobot 未安装，请先运行 ./setup_env.sh"
    exit 1
}

# 检查 CUDA
echo ""
echo "检查 CUDA..."
python3 -c "
import torch
if torch.cuda.is_available():
    print(f'✓ CUDA 可用: {torch.version.cuda}')
    print(f'  设备数量: {torch.cuda.device_count()}')
    print(f'  当前设备: {torch.cuda.get_device_name(0)}')
else:
    print('⚠ CUDA 不可用，将使用 CPU')
"

# 显示 LeRobot 信息
echo ""
echo "LeRobot 信息:"
if command -v lerobot-info &> /dev/null; then
    lerobot-info
else
    echo "⚠ lerobot-info 命令不可用"
fi

echo ""
echo "=========================================="
echo "环境准备完成！"
echo "=========================================="
echo ""
echo "可用命令："
echo "1. 训练 ACT 模型:"
echo "   python scripts/train_act.py --dataset.repo_id lerobot/aloha_mobile_cabinet"
echo ""
echo "2. 训练 Pi 0.5 模型:"
echo "   python scripts/train_pi05.py --dataset.repo_id your_dataset"
echo ""
echo "3. 部署模型:"
echo "   python scripts/deploy_model.py --policy_path your_model_path --policy_type act"
echo ""
