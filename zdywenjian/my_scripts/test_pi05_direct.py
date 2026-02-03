#!/usr/bin/env python3
"""
Pi 0.5 直接测试脚本（建议在 venv 中运行）
用于快速测试 Pi 0.5 是否已安装并可进行推理。

注意：
- 本脚本不会尝试自动 pip 安装依赖（在 venv 中使用 --user 会失败）。
- 如缺依赖，请在你的虚拟环境中手动安装后再运行。
"""

import sys
import argparse
from pathlib import Path

def _in_venv() -> bool:
    # sys.base_prefix 在 venv 中与 sys.prefix 不同
    return getattr(sys, "base_prefix", sys.prefix) != sys.prefix

def check_env():
    """检查必要的包是否可用（不自动安装）"""
    print("=" * 60)
    print("检查 Python 环境...")
    print("=" * 60)
    
    print(f"Python 版本: {sys.version}")
    print(f"Python 路径: {sys.executable}")
    print(f"是否在 venv 中: {'是' if _in_venv() else '否'}")
    
    # 检查必要的包
    required_packages = {
        'lerobot': 'lerobot',
        'torch': 'torch',
        'huggingface_hub': 'huggingface_hub',
    }
    
    missing_packages: list[str] = []
    for module, package in required_packages.items():
        try:
            __import__(module)
            print(f"✓ {module} 已安装")
        except ImportError:
            print(f"✗ {module} 未安装")
            missing_packages.append(package)
    
    if missing_packages:
        print("\n✗ 环境缺少依赖，无法继续。请在虚拟环境中手动安装：")
        print(f"  python -m pip install {' '.join(missing_packages)}")
        return False
    
    # 检查 Pi 0.5 特定模块
    print("\n检查 Pi 0.5 模块...")
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        print("✓ Pi 0.5 模块可用")
    except ImportError:
        print("✗ Pi 0.5 模块不可用（无法导入 PI05Policy）")
        print("  说明：你当前安装的 lerobot 可能不包含 Pi0.5 模块，或依赖不完整。")
        print("  建议：使用你项目里已验证可用的 venv（或重新安装/升级 lerobot）。")
        return False
    
    return True

def test_inference(policy_path: str, device: str):
    """测试推理"""
    print("\n" + "=" * 60)
    print("测试 Pi 0.5 推理")
    print("=" * 60)
    
    try:
        import torch
        import numpy as np
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        
        # 检查设备
        if device == "cuda" and not torch.cuda.is_available():
            print("⚠ CUDA 不可用，切换为 CPU")
            device = "cpu"
        print(f"使用设备: {device}")
        
        # 加载模型
        print(f"\n加载模型: {policy_path}")
        
        try:
            # 既支持 Hub repo_id，也支持本地目录
            if Path(policy_path).exists():
                policy = PI05Policy.from_pretrained(policy_path)
            else:
                policy = PI05Policy.from_pretrained(policy_path)
            policy = policy.to(device)
            policy.eval()
            print("✓ 模型加载成功")
        except Exception as e:
            print(f"✗ 模型加载失败: {e}")
            print("\n可能原因：路径不对 / 权重不完整 / 需要联网下载但网络不可用")
            return False
        
        # 创建模拟观察
        # 注意：PI05Policy 期望的 key 往往是 LeRobotDataset/PolicyFeature 风格命名，
        # 例如 observation.images.base_0_rgb / left_wrist_0_rgb / right_wrist_0_rgb。
        print("\n创建模拟观察数据...")
        mock_img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        # PI05/SigLIP 视觉塔通常期望 CHW（channels-first）
        mock_img_t = torch.from_numpy(mock_img).permute(2, 0, 1).unsqueeze(0)  # uint8 NCHW
        observation = {
            # 常见视觉输入（按 policy 期望命名）
            "observation.images.base_0_rgb": mock_img_t,
            "observation.images.left_wrist_0_rgb": mock_img_t,
            "observation.images.right_wrist_0_rgb": mock_img_t,
            # 机器人状态（这里用简化的 state 向量；真实部署时应来自机器人观测）
            "state": torch.from_numpy(np.random.randn(7).astype(np.float32)),
            # 语言输入（PI05 期望 tokens/mask；真实部署应由 tokenizer 产出）
            "observation.language.tokens": torch.zeros((1, 1), dtype=torch.long),
            "observation.language.attention_mask": torch.ones((1, 1), dtype=torch.bool),
        }
        print(f"✓ 观察数据创建成功")
        print(f"  - 图像形状: {mock_img.shape}")
        print(f"  - 状态形状: {observation['state'].shape}")
        print("  - 语言 tokens/mask: 已填充（dummy）")
        
        # 执行推理
        print("\n执行推理...")
        with torch.no_grad():
            action = policy.select_action(observation)
        
        if isinstance(action, torch.Tensor):
            action = action.cpu().numpy()
        
        print(f"✓ 推理成功！")
        print(f"  - 动作形状: {action.shape}")
        print(f"  - 动作范围: [{action.min():.3f}, {action.max():.3f}]")
        print(f"  - 动作示例: {action.flatten()[:5]}")
        
        return True
        
    except Exception as e:
        print(f"✗ 推理测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "=" * 60)
    print("Pi 0.5 直接测试（建议在 venv 中运行）")
    print("=" * 60)
    
    parser = argparse.ArgumentParser(description="Pi0.5 直接推理测试（不自动安装依赖）")
    parser.add_argument(
        "--policy_path",
        type=str,
        default="lerobot/pi05_base",
        help="模型路径：Hub repo_id 或本地目录（默认: lerobot/pi05_base）",
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="推理设备（默认: cuda）",
    )
    args = parser.parse_args()

    # 检查环境
    if not check_env():
        print("\n✗ 环境检查失败：请先修复依赖/安装，再重试。")
        return 1
    
    # 测试推理
    if not test_inference(policy_path=args.policy_path, device=args.device):
        print("\n✗ 推理测试失败")
        return 1
    
    print("\n" + "=" * 60)
    print("🎉 所有测试通过！Pi 0.5 可以正常进行推理。")
    print("=" * 60)
    print("\n下一步:")
    print("1. 准备数据集进行训练")
    print("2. 连接真实硬件进行部署")
    print("3. 使用 lerobot-record 进行实际评估")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
