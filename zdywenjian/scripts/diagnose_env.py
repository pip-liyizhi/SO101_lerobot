#!/usr/bin/env python3
"""
环境诊断脚本
检查当前环境状态并提供安装建议
"""

import sys
import subprocess
import os
from pathlib import Path

def check_command(cmd):
    """检查命令是否可用"""
    try:
        result = subprocess.run(
            ["which", cmd],
            capture_output=True,
            text=True
        )
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, ""

def check_python_module(module):
    """检查 Python 模块是否已安装"""
    try:
        __import__(module)
        return True
    except ImportError:
        return False

def main():
    print("=" * 60)
    print("LeRobot Pi 0.5 环境诊断")
    print("=" * 60)
    print()
    
    # 检查 Python
    print("1. Python 环境")
    print(f"   版本: {sys.version}")
    print(f"   路径: {sys.executable}")
    
    # 检查 pip
    print("\n2. pip 工具")
    pip_available = False
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "--version"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"   ✓ pip 可用: {result.stdout.strip()}")
            pip_available = True
        else:
            print("   ✗ pip 不可用")
    except:
        print("   ✗ pip 不可用")
    
    # 检查 venv
    print("\n3. 虚拟环境支持")
    venv_available = False
    try:
        result = subprocess.run(
            [sys.executable, "-m", "venv", "--help"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("   ✓ venv 模块可用")
            venv_available = True
        else:
            print("   ✗ venv 模块不可用")
    except:
        print("   ✗ venv 模块不可用")
    
    # 检查 conda
    print("\n4. Conda")
    conda_available, conda_path = check_command("conda")
    if conda_available:
        print(f"   ✓ conda 可用: {conda_path}")
    else:
        print("   ✗ conda 不可用")
    
    # 检查已安装的包
    print("\n5. 已安装的 Python 包")
    packages = {
        "lerobot": "LeRobot",
        "torch": "PyTorch",
        "transformers": "Transformers",
        "huggingface_hub": "Hugging Face Hub",
    }
    
    for module, name in packages.items():
        if check_python_module(module):
            print(f"   ✓ {name} 已安装")
        else:
            print(f"   ✗ {name} 未安装")
    
    # 检查 Pi 0.5 模块
    print("\n6. Pi 0.5 模块")
    try:
        from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy
        print("   ✓ Pi 0.5 模块可用")
    except ImportError:
        print("   ✗ Pi 0.5 模块不可用")
    
    # 检查 CUDA
    print("\n7. CUDA 支持")
    if check_python_module("torch"):
        import torch
        if torch.cuda.is_available():
            print(f"   ✓ CUDA 可用: {torch.cuda.get_device_name(0)}")
        else:
            print("   ⚠ CUDA 不可用（将使用 CPU）")
    else:
        print("   ⚠ 无法检查（PyTorch 未安装）")
    
    # 提供安装建议
    print("\n" + "=" * 60)
    print("安装建议")
    print("=" * 60)
    
    if not pip_available:
        print("\n⚠ pip 不可用，需要先安装 pip")
        print("\n选项 A: 安装系统包（需要 sudo）")
        print("  sudo apt update")
        print("  sudo apt install -y python3-pip python3.12-venv")
        print("\n选项 B: 手动安装 pip")
        print("  curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py")
        print("  python3 get-pip.py --user")
        print("  export PATH=$HOME/.local/bin:$PATH")
    
    if not venv_available and pip_available:
        print("\n⚠ venv 不可用，但可以使用 --user 安装")
        print("  pip install --user lerobot[pi]")
    
    if pip_available:
        print("\n✓ 可以开始安装 LeRobot")
        print("\n安装命令:")
        if venv_available:
            print("  1. 创建虚拟环境:")
            print("     python3 -m venv venv")
            print("     source venv/bin/activate")
            print("  2. 安装 LeRobot:")
            print("     pip install lerobot[pi]")
        else:
            print("  使用 --user 安装（不需要虚拟环境）:")
            print("    pip install --user lerobot[pi]")
    
    if conda_available:
        print("\n✓ 可以使用 Conda")
        print("\n安装命令:")
        print("  conda create -n lerobot python=3.10 -y")
        print("  conda activate lerobot")
        print("  pip install lerobot[pi]")
    
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)

if __name__ == "__main__":
    main()
