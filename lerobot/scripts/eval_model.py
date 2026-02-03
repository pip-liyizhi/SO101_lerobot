#!/usr/bin/env python3
"""
模型评估脚本
用于在仿真或真实环境中评估训练好的模型
"""

import argparse
import subprocess
from pathlib import Path


def eval_model(
    policy_path: str,
    env_type: str = "libero",
    env_task: str = "libero_object",
    n_episodes: int = 10,
    device: str = "cuda",
    **kwargs
):
    """
    评估模型
    
    Args:
        policy_path: 模型路径（本地路径或 HF Hub ID）
        env_type: 环境类型（libero, metaworld 等）
        env_task: 任务名称
        n_episodes: 评估回合数
        device: 设备类型
    """
    
    # 构建评估命令
    cmd = [
        "lerobot-eval",
        f"--policy.path={policy_path}",
        f"--env.type={env_type}",
        f"--env.task={env_task}",
        f"--eval.n_episodes={n_episodes}",
        f"--policy.device={device}",
    ]
    
    # 添加额外参数
    for key, value in kwargs.items():
        if value is not None:
            cmd.append(f"--{key}={value}")
    
    print("=" * 60)
    print("开始评估模型")
    print("=" * 60)
    print(f"模型路径: {policy_path}")
    print(f"环境类型: {env_type}")
    print(f"任务: {env_task}")
    print(f"评估回合数: {n_episodes}")
    print(f"设备: {device}")
    print("=" * 60)
    print("\n评估命令:")
    print(" ".join(cmd))
    print("\n" + "=" * 60)
    
    # 执行评估
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 评估完成！")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 评估失败: {e}")
        raise
    except FileNotFoundError:
        print("\n✗ lerobot-eval 命令未找到")
        print("请确保已正确安装 LeRobot")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="评估模型")
    parser.add_argument(
        "--policy_path",
        type=str,
        required=True,
        help="模型路径（本地路径或 HF Hub ID）"
    )
    parser.add_argument(
        "--env_type",
        type=str,
        default="libero",
        help="环境类型（libero, metaworld 等）"
    )
    parser.add_argument(
        "--env_task",
        type=str,
        default="libero_object",
        help="任务名称"
    )
    parser.add_argument(
        "--n_episodes",
        type=int,
        default=10,
        help="评估回合数"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型"
    )
    
    args = parser.parse_args()
    
    eval_model(
        policy_path=args.policy_path,
        env_type=args.env_type,
        env_task=args.env_task,
        n_episodes=args.n_episodes,
        device=args.device
    )
