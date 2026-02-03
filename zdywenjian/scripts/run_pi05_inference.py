#!/usr/bin/env python3
"""
Pi 0.5 推理运行脚本
用于在实际场景中运行 Pi 0.5 推理（支持真实硬件或模拟）
"""

import argparse
import torch
import numpy as np
import time
from pathlib import Path


def load_policy(policy_path, device="cuda"):
    """加载 Pi 0.5 策略"""
    print(f"正在加载模型: {policy_path}")
    
    try:
        from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy
        
        if Path(policy_path).exists():
            # 本地路径
            policy = Pi05Policy.from_pretrained(policy_path)
        else:
            # Hugging Face Hub ID
            policy = Pi05Policy.from_pretrained(policy_path)
        
        policy = policy.to(device)
        policy.eval()
        print(f"✓ 模型加载成功，设备: {device}")
        return policy
    except Exception as e:
        print(f"✗ 模型加载失败: {e}")
        raise


def create_mock_robot():
    """创建模拟机器人（用于测试）"""
    class MockRobot:
        def __init__(self):
            self.step = 0
        
        def get_observation(self):
            """返回模拟观察"""
            return {
                "image": np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8),
                "state": np.random.randn(7).astype(np.float32),
                "instruction": "Pick up the block"
            }
        
        def send_action(self, action):
            """模拟发送动作"""
            self.step += 1
            if self.step % 10 == 0:
                print(f"  步骤 {self.step}: 发送动作 {action[:3]}...")
    
    return MockRobot()


def run_inference_loop(policy, robot, num_steps=100, frequency=10.0):
    """运行推理循环"""
    print(f"\n开始推理循环 (频率: {frequency} Hz, 步数: {num_steps})")
    print("按 Ctrl+C 停止\n")
    
    dt = 1.0 / frequency
    policy.reset() if hasattr(policy, 'reset') else None
    
    try:
        for step in range(num_steps):
            start_time = time.time()
            
            # 获取观察
            observation = robot.get_observation()
            
            # 执行推理
            with torch.no_grad():
                action = policy.select_action(observation)
            
            if isinstance(action, torch.Tensor):
                action = action.cpu().numpy()
            
            # 发送动作
            robot.send_action(action)
            
            # 控制频率
            elapsed = time.time() - start_time
            sleep_time = max(0, dt - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)
            
            if (step + 1) % 50 == 0:
                actual_freq = 1.0 / elapsed if elapsed > 0 else 0
                print(f"  步骤 {step + 1}/{num_steps}, 实际频率: {actual_freq:.2f} Hz")
    
    except KeyboardInterrupt:
        print("\n\n推理循环已停止")
    except Exception as e:
        print(f"\n错误: {e}")
        raise


def main():
    parser = argparse.ArgumentParser(description="运行 Pi 0.5 推理")
    parser.add_argument(
        "--policy_path",
        type=str,
        default="lerobot/pi05_base",
        help="模型路径（本地路径或 HF Hub ID）"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型"
    )
    parser.add_argument(
        "--num_steps",
        type=int,
        default=100,
        help="推理步数"
    )
    parser.add_argument(
        "--frequency",
        type=float,
        default=10.0,
        help="控制频率 (Hz)"
    )
    parser.add_argument(
        "--robot_type",
        type=str,
        default="mock",
        help="机器人类型（'mock' 用于测试，或真实机器人类型）"
    )
    parser.add_argument(
        "--robot_port",
        type=str,
        default=None,
        help="机器人端口（仅用于真实机器人）"
    )
    
    args = parser.parse_args()
    
    # 检查设备
    if args.device == "cuda" and not torch.cuda.is_available():
        print("⚠ CUDA 不可用，使用 CPU")
        args.device = "cpu"
    
    print("=" * 60)
    print("Pi 0.5 推理运行")
    print("=" * 60)
    print(f"模型路径: {args.policy_path}")
    print(f"设备: {args.device}")
    print(f"机器人类型: {args.robot_type}")
    print("=" * 60)
    
    # 加载策略
    policy = load_policy(args.policy_path, device=args.device)
    
    # 创建机器人
    if args.robot_type == "mock":
        print("\n使用模拟机器人（用于测试）")
        robot = create_mock_robot()
    else:
        # 这里可以添加真实机器人的加载逻辑
        print(f"\n加载真实机器人: {args.robot_type}")
        raise NotImplementedError(f"真实机器人 {args.robot_type} 的加载逻辑需要实现")
    
    # 运行推理循环
    run_inference_loop(
        policy=policy,
        robot=robot,
        num_steps=args.num_steps,
        frequency=args.frequency
    )
    
    print("\n✓ 推理完成！")


if __name__ == "__main__":
    main()
