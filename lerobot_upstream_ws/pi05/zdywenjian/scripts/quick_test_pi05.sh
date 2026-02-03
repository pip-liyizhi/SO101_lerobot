#!/bin/bash
# Pi 0.5 快速测试脚本
# 自动安装环境并测试推理

set -e

echo "=========================================="
echo "Pi 0.5 快速测试和推理验证"
echo "=========================================="

cd "$(dirname "$0")/.."

# 步骤1: 检查并安装基础环境
if [ ! -d "venv" ]; then
    echo ""
    echo "步骤 1/4: 安装基础环境..."
    echo "=========================================="
    chmod +x setup_env.sh
    ./setup_env.sh
else
    echo "✓ 虚拟环境已存在"
fi

# 激活虚拟环境
source venv/bin/activate

# 步骤2: 安装 Pi 0.5 依赖
echo ""
echo "步骤 2/4: 安装 Pi 0.5 依赖..."
echo "=========================================="
if ! python3 -c "from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy" 2>/dev/null; then
    echo "安装 Pi 0.5 依赖..."
    if [ -d "lerobot" ] && [ -f "lerobot/setup.py" ]; then
        cd lerobot
        pip install -e ".[pi]"
        cd ..
    else
        pip install "lerobot[pi]"
    fi
else
    echo "✓ Pi 0.5 依赖已安装"
fi

# 步骤3: 检查 Hugging Face 登录
echo ""
echo "步骤 3/4: 检查 Hugging Face Hub..."
echo "=========================================="
if huggingface-cli whoami &> /dev/null; then
    echo "✓ 已登录 Hugging Face Hub"
    huggingface-cli whoami
else
    echo "⚠ 未登录 Hugging Face Hub"
    echo "请运行: huggingface-cli login --token YOUR_TOKEN"
    echo "或设置环境变量: export HUGGINGFACE_TOKEN=YOUR_TOKEN"
    read -p "是否现在登录? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        huggingface-cli login
    fi
fi

# 步骤4: 测试推理
echo ""
echo "步骤 4/4: 测试 Pi 0.5 推理..."
echo "=========================================="
python3 scripts/test_pi05_inference.py

echo ""
echo "=========================================="
echo "测试完成！"
echo "=========================================="
