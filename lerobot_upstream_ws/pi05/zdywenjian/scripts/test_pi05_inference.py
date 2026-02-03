#!/usr/bin/env python3
"""
Pi 0.5 推理测试脚本
用于测试 Pi 0.5 模型的推理功能（不需要真实硬件）
"""

import torch
import numpy as np
from pathlib import Path
import sys


def test_model_loading():
    """测试模型加载"""
    print("=" * 60)
    print("测试 Pi 0.5 模型加载")
    print("=" * 60)
    
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        print("✓ Pi05Policy 模块导入成功")
    except ImportError as e:
        print(f"✗ Pi05Policy 导入失败: {e}")
        print("请运行: pip install -e \".[pi]\"")
        return None
    
    # 尝试加载预训练模型
    model_id = "lerobot/pi05_base"
    print(f"\n正在加载预训练模型: {model_id}")
    print("这可能需要几分钟时间（首次下载）...")
    
    try:
        policy = PI05Policy.from_pretrained(model_id)
        print(f"✓ 模型加载成功: {model_id}")
        return policy
    except Exception as e:
        print(f"✗ 模型加载失败: {e}")
        print("\n可能的原因:")
        print("1. 未登录 Hugging Face Hub: huggingface-cli login")
        print("2. 网络连接问题")
        print("3. 模型路径错误")
        return None


def create_mock_observation(num_cameras=1, image_size=(224, 224), num_joints=7):
    """创建模拟观察数据"""
    observation = {}
    
    # 添加图像（模拟相机输入）
    for i in range(num_cameras):
        camera_name = f"camera_{i}" if num_cameras > 1 else "image"
        # 创建随机 RGB 图像 (H, W, C)
        observation[camera_name] = np.random.randint(0, 255, (*image_size, 3), dtype=np.uint8)
    
    # 添加关节状态（模拟机器人状态）
    observation["state"] = np.random.randn(num_joints).astype(np.float32)
    
    # 添加语言指令（Pi 0.5 支持）
    observation["instruction"] = "Pick up the block"
    
    return observation


def test_inference(policy, device="cuda"):
    """测试推理功能"""
    print("\n" + "=" * 60)
    print("测试 Pi 0.5 推理")
    print("=" * 60)
    
    # 检查设备
    if device == "cuda" and not torch.cuda.is_available():
        print("⚠ CUDA 不可用，使用 CPU")
        device = "cpu"
    
    policy = policy.to(device)
    policy.eval()
    print(f"✓ 模型已移动到设备: {device}")
    
    # 创建模拟观察
    print("\n创建模拟观察数据...")
    observation = create_mock_observation(
        num_cameras=1,
        image_size=(224, 224),
        num_joints=7
    )
    
    print(f"✓ 观察数据创建成功")
    print(f"  - 图像形状: {observation['image'].shape}")
    print(f"  - 状态形状: {observation['state'].shape}")
    print(f"  - 指令: {observation['instruction']}")
    
    # 准备输入（转换为字典格式，Pi 0.5 期望的格式）
    # 注意：实际使用时，观察数据应该来自机器人
    obs_dict = {
        "image": observation["image"],
        "state": observation["state"],
        "instruction": observation["instruction"]
    }
    
    # 执行推理
    print("\n执行推理...")
    try:
        with torch.no_grad():
            action = policy.select_action(obs_dict)
        
        if isinstance(action, torch.Tensor):
            action = action.cpu().numpy()
        
        print(f"✓ 推理成功！")
        print(f"  - 动作形状: {action.shape}")
        print(f"  - 动作范围: [{action.min():.3f}, {action.max():.3f}]")
        print(f"  - 动作示例: {action.flatten()[:5]}")
        
        return True
    except Exception as e:
        print(f"✗ 推理失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_batch_inference(policy, device="cuda", batch_size=2):
    """测试批量推理"""
    print("\n" + "=" * 60)
    print(f"测试批量推理 (batch_size={batch_size})")
    print("=" * 60)
    
    if device == "cuda" and not torch.cuda.is_available():
        device = "cpu"
    
    policy = policy.to(device)
    policy.eval()
    
    # 创建批量观察
    observations = []
    for i in range(batch_size):
        obs = create_mock_observation(
            num_cameras=1,
            image_size=(224, 224),
            num_joints=7
        )
        observations.append(obs)
    
    print(f"✓ 创建了 {batch_size} 个观察样本")
    
    # 执行批量推理
    print("执行批量推理...")
    try:
        actions = []
        with torch.no_grad():
            for obs in observations:
                obs_dict = {
                    "image": obs["image"],
                    "state": obs["state"],
                    "instruction": obs["instruction"]
                }
                action = policy.select_action(obs_dict)
                if isinstance(action, torch.Tensor):
                    action = action.cpu().numpy()
                actions.append(action)
        
        print(f"✓ 批量推理成功！")
        print(f"  - 处理了 {len(actions)} 个样本")
        print(f"  - 每个动作形状: {actions[0].shape}")
        
        return True
    except Exception as e:
        print(f"✗ 批量推理失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("Pi 0.5 推理测试")
    print("=" * 60)
    print()
    
    # 测试模型加载
    policy = test_model_loading()
    if policy is None:
        print("\n✗ 无法继续测试：模型加载失败")
        return 1
    
    # 检查设备
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"\n使用设备: {device}")
    if device == "cuda":
        print(f"  GPU: {torch.cuda.get_device_name(0)}")
        print(f"  显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    
    # 测试单次推理
    inference_ok = test_inference(policy, device=device)
    
    # 测试批量推理
    batch_ok = test_batch_inference(policy, device=device, batch_size=2)
    
    # 总结
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    print(f"模型加载: ✓ 成功")
    print(f"单次推理: {'✓ 成功' if inference_ok else '✗ 失败'}")
    print(f"批量推理: {'✓ 成功' if batch_ok else '✗ 失败'}")
    
    if inference_ok and batch_ok:
        print("\n🎉 所有推理测试通过！Pi 0.5 可以正常进行推理。")
        print("\n下一步:")
        print("1. 准备数据集进行训练")
        print("2. 连接真实硬件进行部署")
        print("3. 使用 lerobot-record 进行实际评估")
        return 0
    else:
        print("\n⚠ 部分测试失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
