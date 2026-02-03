#!/bin/bash
# 下载 Paligemma Tokenizer（需要登录 Hugging Face）
# 归档于 lerobot_upstream_ws/zdywenjian/scripts，运行时需从工作空间根或本脚本所在目录执行

set -e

# 脚本所在目录与工作空间根（lerobot_upstream_ws）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
WS_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "======================================================================"
echo "下载 Paligemma Tokenizer"
echo "======================================================================"
echo ""
echo "注意：此模型需要："
echo "1. 登录 Hugging Face 账号"
echo "2. 同意 Google 的使用许可"
echo ""
echo "如果尚未登录，请先运行："
echo "  huggingface-cli login"
echo ""
echo "======================================================================"
echo ""

# 检查是否已登录
if ! huggingface-cli whoami &>/dev/null; then
    echo "⚠️  未检测到 Hugging Face 登录"
    echo ""
    echo "请先登录："
    echo "  huggingface-cli login"
    echo ""
    echo "登录后，访问以下链接同意许可："
    echo "  https://huggingface.co/google/paligemma-3b-pt-224"
    echo ""
    read -p "是否现在登录？(y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        huggingface-cli login
    else
        echo "请稍后手动登录并运行此脚本"
        exit 1
    fi
fi

echo "✓ 已登录 Hugging Face"
echo ""

# 激活虚拟环境（使用工作空间下的 venv_gpu）
source "$WS_ROOT/venv_gpu/bin/activate"

# 下载 tokenizer
echo "正在下载 tokenizer 文件..."
python3 << 'PYTHON'
from huggingface_hub import snapshot_download, login
import os

cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
os.makedirs(cache_dir, exist_ok=True)

print("正在下载 google/paligemma-3b-pt-224 tokenizer...")
try:
    snapshot_download(
        repo_id="google/paligemma-3b-pt-224",
        cache_dir=cache_dir,
        local_files_only=False,
        allow_patterns=["tokenizer*", "*.json", "*.txt", "*.model"]
    )
    print("✓ Tokenizer 下载完成！")
except Exception as e:
    print(f"✗ 下载失败: {e}")
    print("")
    print("可能的原因：")
    print("1. 尚未同意 Google 的使用许可")
    print("   请访问: https://huggingface.co/google/paligemma-3b-pt-224")
    print("   登录后点击 'Agree and access repository'")
    print("")
    print("2. 网络连接问题")
    print("   可以尝试设置镜像: export HF_ENDPOINT=https://hf-mirror.com")
    exit(1)
PYTHON

echo ""
echo "验证 tokenizer..."
python3 "$SCRIPT_DIR/check_tokenizer.py"
