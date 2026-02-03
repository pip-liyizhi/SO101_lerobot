#!/usr/bin/env python3
"""
模型部署脚本
用于在真实硬件上部署训练好的 ACT 或 Pi 0.5 模型
"""

import argparse
import time
import numpy as np
from pathlib import Path
import torch

try:
    from lerobot.common.policies.act.modeling_act import ACTPolicy
    from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy
    from lerobot.common.policies.policy import Policy
except ImportError:
    print("警告: 无法导入 LeRobot 策略模块，请确保已正确安装 LeRobot")
    Policy = None


class ModelDeployer:
    """模型部署器，用于在硬件上运行推理"""
    
    def __init__(
        self,
        policy_path: str,
        policy_type: str = "act",
        device: str = "cuda",
        robot_config: dict = None
    ):
        """
        初始化模型部署器
        
        Args:
            policy_path: 模型路径（本地路径或 Hugging Face Hub ID）
            policy_type: 策略类型（"act" 或 "pi05"）
            device: 设备类型
            robot_config: 机器人配置字典
        """
        self.policy_path = policy_path
        self.policy_type = policy_type.lower()
        self.device = device
        self.robot_config = robot_config or {}
        
        # 加载策略
        self.policy = self._load_policy()
        self.policy.eval()
        
        print(f"✓ 成功加载 {self.policy_type.upper()} 模型: {policy_path}")
    
    def _load_policy(self) -> Policy:
        """加载策略模型"""
        if Policy is None:
            raise ImportError("LeRobot 未正确安装，无法加载策略")
        
        # 根据策略类型加载
        if self.policy_type == "act":
            policy = ACTPolicy.load_from_checkpoint(
                self.policy_path,
                device=self.device
            )
        elif self.policy_type == "pi05":
            policy = Pi05Policy.load_from_checkpoint(
                self.policy_path,
                device=self.device
            )
        else:
            raise ValueError(f"不支持的策略类型: {self.policy_type}")
        
        return policy
    
    def select_action(self, observation: dict) -> np.ndarray:
        """
        根据观察选择动作
        
        Args:
            observation: 观察字典，包含图像、关节位置等
            
        Returns:
            action: 动作数组
        """
        with torch.no_grad():
            action = self.policy.select_action(observation)
        
        return action.cpu().numpy()
    
    def reset(self):
        """重置策略状态（用于有状态策略）"""
        if hasattr(self.policy, 'reset'):
            self.policy.reset()
    
    def run_inference_loop(
        self,
        robot,
        max_steps: int = None,
        frequency: float = 10.0,
        action_filter: callable = None
    ):
        """
        运行推理循环
        
        Args:
            robot: 机器人对象（必须实现 get_observation() 和 send_action()）
            max_steps: 最大步数（None 表示无限循环）
            frequency: 控制频率（Hz）
            action_filter: 动作过滤器函数（可选，用于平滑或裁剪动作）
        """
        if not hasattr(robot, 'get_observation') or not hasattr(robot, 'send_action'):
            raise ValueError("机器人对象必须实现 get_observation() 和 send_action() 方法")
        
        self.reset()
        
        step = 0
        dt = 1.0 / frequency
        print(f"\n开始推理循环 (频率: {frequency} Hz)")
        print("按 Ctrl+C 停止")
        
        try:
            while max_steps is None or step < max_steps:
                start_time = time.time()
                
                # 获取观察
                observation = robot.get_observation()
                
                # 选择动作
                action = self.select_action(observation)
                
                # 应用动作过滤器（如果提供）
                if action_filter is not None:
                    action = action_filter(action)
                
                # 发送动作到机器人
                robot.send_action(action)
                
                # 控制频率
                elapsed = time.time() - start_time
                sleep_time = max(0, dt - elapsed)
                if sleep_time > 0:
                    time.sleep(sleep_time)
                
                step += 1
                if step % 100 == 0:
                    actual_freq = 1.0 / (time.time() - start_time) if elapsed > 0 else 0
                    print(f"步骤 {step}, 实际频率: {actual_freq:.2f} Hz")
        
        except KeyboardInterrupt:
            print("\n\n推理循环已停止")
        except Exception as e:
            print(f"\n错误: {e}")
            raise


def smooth_action_filter(alpha: float = 0.5):
    """
    创建动作平滑滤波器
    
    Args:
        alpha: 平滑系数 (0-1)，越大越平滑
        
    Returns:
        过滤器函数
    """
    prev_action = None
    
    def filter_func(action: np.ndarray) -> np.ndarray:
        nonlocal prev_action
        if prev_action is None:
            prev_action = action
            return action
        smoothed = alpha * prev_action + (1 - alpha) * action
        prev_action = smoothed
        return smoothed
    
    return filter_func


def clip_action_filter(action_min: np.ndarray, action_max: np.ndarray):
    """
    创建动作裁剪滤波器
    
    Args:
        action_min: 最小动作值
        action_max: 最大动作值
        
    Returns:
        过滤器函数
    """
    def filter_func(action: np.ndarray) -> np.ndarray:
        return np.clip(action, action_min, action_max)
    
    return filter_func


def deploy_model(
    policy_path: str,
    policy_type: str = "act",
    robot_type: str = None,
    device: str = "cuda",
    max_steps: int = None,
    frequency: float = 10.0,
    enable_action_smoothing: bool = True,
    action_smoothing_alpha: float = 0.5
):
    """
    部署模型到硬件
    
    Args:
        policy_path: 模型路径
        policy_type: 策略类型
        robot_type: 机器人类型（需要导入对应的机器人类）
        device: 设备类型
        max_steps: 最大推理步数
        frequency: 控制频率
        enable_action_smoothing: 是否启用动作平滑
        action_smoothing_alpha: 动作平滑系数
    """
    print("=" * 60)
    print("模型部署")
    print("=" * 60)
    print(f"策略类型: {policy_type.upper()}")
    print(f"模型路径: {policy_path}")
    print(f"设备: {device}")
    print("=" * 60)
    
    # 初始化部署器
    deployer = ModelDeployer(
        policy_path=policy_path,
        policy_type=policy_type,
        device=device
    )
    
    # 加载机器人（示例，需要根据实际硬件调整）
    if robot_type is None:
        print("\n警告: 未指定机器人类型，将使用模拟机器人")
        print("请在代码中实现真实的机器人连接")
        
        # 创建一个简单的模拟机器人示例
        class MockRobot:
            def __init__(self):
                self.step = 0
            
            def get_observation(self):
                # 返回模拟观察
                return {
                    "image": np.random.rand(224, 224, 3).astype(np.uint8),
                    "state": np.random.rand(7).astype(np.float32)
                }
            
            def send_action(self, action):
                # 模拟发送动作
                self.step += 1
                if self.step % 100 == 0:
                    print(f"发送动作: {action[:3]}...")  # 只打印前3个元素
        
        robot = MockRobot()
    else:
        # 这里应该根据 robot_type 加载真实的机器人
        # 例如:
        # from lerobot.robots.myrobot import MyRobot
        # robot = MyRobot(config=...)
        # robot.connect()
        raise NotImplementedError(f"机器人类型 {robot_type} 的加载逻辑需要实现")
    
    # 创建动作过滤器
    action_filters = []
    
    if enable_action_smoothing:
        smooth_filter = smooth_action_filter(alpha=action_smoothing_alpha)
        action_filters.append(smooth_filter)
        print(f"✓ 启用动作平滑 (alpha={action_smoothing_alpha})")
    
    # 组合所有过滤器
    def combined_filter(action):
        for f in action_filters:
            action = f(action)
        return action
    
    # 运行推理循环
    deployer.run_inference_loop(
        robot=robot,
        max_steps=max_steps,
        frequency=frequency,
        action_filter=combined_filter if action_filters else None
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="部署模型到硬件")
    parser.add_argument(
        "--policy_path",
        type=str,
        required=True,
        help="模型路径（本地路径或 HF Hub ID）"
    )
    parser.add_argument(
        "--policy_type",
        type=str,
        default="act",
        choices=["act", "pi05"],
        help="策略类型"
    )
    parser.add_argument(
        "--robot_type",
        type=str,
        default=None,
        help="机器人类型（需要实现对应的加载逻辑）"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型"
    )
    parser.add_argument(
        "--max_steps",
        type=int,
        default=None,
        help="最大推理步数（None 表示无限）"
    )
    parser.add_argument(
        "--frequency",
        type=float,
        default=10.0,
        help="控制频率 (Hz)"
    )
    parser.add_argument(
        "--enable_action_smoothing",
        action="store_true",
        help="启用动作平滑"
    )
    parser.add_argument(
        "--action_smoothing_alpha",
        type=float,
        default=0.5,
        help="动作平滑系数 (0-1)"
    )
    
    args = parser.parse_args()
    
    deploy_model(
        policy_path=args.policy_path,
        policy_type=args.policy_type,
        robot_type=args.robot_type,
        device=args.device,
        max_steps=args.max_steps,
        frequency=args.frequency,
        enable_action_smoothing=args.enable_action_smoothing,
        action_smoothing_alpha=args.action_smoothing_alpha
    )
