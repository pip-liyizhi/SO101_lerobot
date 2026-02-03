#!/usr/bin/env python3
"""
Pi 0.5 环境测试脚本
用于验证 Pi 0.5 环境是否正确配置
"""

import sys
from pathlib import Path


def test_imports():
    """测试必要的导入"""
    print("=" * 60)
    print("测试 Python 包导入...")
    print("=" * 60)
    
    try:
        import lerobot
        print("✓ lerobot 导入成功")
    except ImportError as e:
        print(f"✗ lerobot 导入失败: {e}")
        return False
    
    try:
        from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy
        print("✓ Pi05Policy 导入成功")
    except ImportError as e:
        print(f"✗ Pi05Policy 导入失败: {e}")
        print("  请运行: pip install -e \".[pi]\"")
        return False
    
    try:
        import torch
        print(f"✓ PyTorch 版本: {torch.__version__}")
    except ImportError as e:
        print(f"✗ PyTorch 导入失败: {e}")
        return False
    
    try:
        from huggingface_hub import hf_hub_download
        print("✓ Hugging Face Hub 可用")
    except ImportError as e:
        print(f"✗ Hugging Face Hub 导入失败: {e}")
        return False
    
    return True


def test_cuda():
    """测试 CUDA 可用性"""
    print("\n" + "=" * 60)
    print("测试 CUDA...")
    print("=" * 60)
    
    try:
        import torch
        if torch.cuda.is_available():
            print(f"✓ CUDA 可用")
            print(f"  设备名称: {torch.cuda.get_device_name(0)}")
            print(f"  CUDA 版本: {torch.version.cuda}")
            print(f"  显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
            return True
        else:
            print("⚠ CUDA 不可用，将使用 CPU（训练会很慢）")
            return False
    except Exception as e:
        print(f"✗ CUDA 测试失败: {e}")
        return False


def test_pretrained_model():
    """测试预训练模型访问"""
    print("\n" + "=" * 60)
    print("测试预训练模型访问...")
    print("=" * 60)
    
    try:
        from huggingface_hub import HfApi
        api = HfApi()
        
        # 检查模型是否存在
        model_id = "lerobot/pi05_base"
        try:
            model_info = api.model_info(model_id)
            print(f"✓ 可以访问预训练模型: {model_id}")
            print(f"  模型 ID: {model_info.id}")
            return True
        except Exception as e:
            print(f"⚠ 无法访问模型 {model_id}: {e}")
            print("  请确保已登录: huggingface-cli login")
            return False
    except Exception as e:
        print(f"✗ 预训练模型测试失败: {e}")
        return False


def test_cli_tools():
    """测试 CLI 工具"""
    print("\n" + "=" * 60)
    print("测试 CLI 工具...")
    print("=" * 60)
    
    import shutil
    
    tools = {
        "lerobot-train": "训练模型",
        "lerobot-record": "录制数据/评估",
        "lerobot-eval": "评估模型",
        "lerobot-teleoperate": "遥操作",
    }
    
    all_ok = True
    for tool, desc in tools.items():
        if shutil.which(tool):
            print(f"✓ {tool} 可用 ({desc})")
        else:
            print(f"✗ {tool} 不可用 ({desc})")
            all_ok = False
    
    return all_ok


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("Pi 0.5 环境测试")
    print("=" * 60)
    print()
    
    results = {
        "导入测试": test_imports(),
        "CUDA 测试": test_cuda(),
        "预训练模型": test_pretrained_model(),
        "CLI 工具": test_cli_tools(),
    }
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有测试通过！环境配置正确。")
        return 0
    else:
        print("✗ 部分测试失败，请检查环境配置。")
        print("\n建议:")
        print("1. 运行: ./scripts/setup_pi05.sh")
        print("2. 检查: huggingface-cli login")
        print("3. 检查: wandb login（可选）")
        return 1


if __name__ == "__main__":
    sys.exit(main())
