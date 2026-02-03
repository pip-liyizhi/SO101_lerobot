#!/usr/bin/env python3
"""
Pi 0.5 模型评估脚本
用于在真实硬件或仿真环境中评估训练好的 Pi 0.5 模型
基于官方文档: https://huggingface.co/docs/lerobot/pi05
"""

import argparse
import subprocess
import shutil
from pathlib import Path


def command_exists(cmd):
    """检查命令是否存在"""
    return shutil.which(cmd) is not None


def eval_pi05(
    policy_path: str,
    robot_type: str,
    robot_port: str = None,
    robot_id: str = "my_robot",
    dataset_repo_id: str = None,
    num_episodes: int = 10,
    task_description: str = None,
    cameras: dict = None,
    device: str = "cuda",
    display_data: bool = True,
    **kwargs
):
    """
    评估 Pi 0.5 模型
    
    Args:
        policy_path: 模型路径（本地路径或 HF Hub ID，如 "lerobot/pi05_base"）
        robot_type: 机器人类型（如 "so100_follower"）
        robot_port: 机器人端口（如 "/dev/ttyUSB0"）
        robot_id: 机器人 ID
        dataset_repo_id: 评估数据集仓库 ID（用于保存评估结果）
        num_episodes: 评估回合数
        task_description: 任务描述
        cameras: 相机配置字典
        device: 设备类型
        display_data: 是否显示数据
    """
    
    # 使用 lerobot-record 进行评估
    if not command_exists("lerobot-record"):
        raise RuntimeError("lerobot-record 命令不可用，请确保已正确安装 LeRobot")
    
    cmd = ["lerobot-record"]
    
    # 机器人配置
    cmd.extend([
        f"--robot.type={robot_type}",
        f"--robot.id={robot_id}",
    ])
    
    if robot_port:
        cmd.append(f"--robot.port={robot_port}")
    
    # 相机配置
    if cameras:
        # 将字典转换为 YAML 格式字符串
        import yaml
        cameras_str = yaml.dump(cameras, default_flow_style=False)
        cmd.append(f"--robot.cameras={cameras_str}")
    
    # 策略配置
    cmd.append(f"--control.policy.path={policy_path}")
    cmd.append(f"--policy.device={device}")
    
    # 数据集配置
    if dataset_repo_id:
        cmd.append(f"--dataset.repo_id={dataset_repo_id}")
        cmd.append(f"--dataset.num_episodes={num_episodes}")
    
    if task_description:
        cmd.append(f"--dataset.single_task={task_description}")
    
    # 显示配置
    cmd.append(f"--display_data={'true' if display_data else 'false'}")
    
    # 添加额外参数
    for key, value in kwargs.items():
        if value is not None:
            cmd.append(f"--{key}={value}")
    
    print("=" * 60)
    print("开始评估 Pi 0.5 模型")
    print("=" * 60)
    print(f"模型路径: {policy_path}")
    print(f"机器人类型: {robot_type}")
    print(f"机器人 ID: {robot_id}")
    if robot_port:
        print(f"机器人端口: {robot_port}")
    if dataset_repo_id:
        print(f"评估数据集: {dataset_repo_id}")
        print(f"评估回合数: {num_episodes}")
    if task_description:
        print(f"任务描述: {task_description}")
    print(f"设备: {device}")
    print("=" * 60)
    print("\n评估命令:")
    print(" ".join(cmd))
    print("\n" + "=" * 60)
    
    # 执行评估
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 评估完成！")
        if dataset_repo_id:
            print(f"评估结果已保存到: {dataset_repo_id}")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 评估失败: {e}")
        raise
    except KeyboardInterrupt:
        print("\n\n评估已中断")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="评估 Pi 0.5 模型")
    parser.add_argument(
        "--policy_path",
        type=str,
        required=True,
        help="模型路径（本地路径或 HF Hub ID，如 'lerobot/pi05_base'）"
    )
    parser.add_argument(
        "--robot_type",
        type=str,
        required=True,
        help="机器人类型（如 'so100_follower'）"
    )
    parser.add_argument(
        "--robot_port",
        type=str,
        default=None,
        help="机器人端口（如 '/dev/ttyUSB0'）"
    )
    parser.add_argument(
        "--robot_id",
        type=str,
        default="my_robot",
        help="机器人 ID"
    )
    parser.add_argument(
        "--dataset.repo_id",
        type=str,
        default=None,
        help="评估数据集仓库 ID（用于保存评估结果）"
    )
    parser.add_argument(
        "--num_episodes",
        type=int,
        default=10,
        help="评估回合数"
    )
    parser.add_argument(
        "--task_description",
        type=str,
        default=None,
        help="任务描述"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型"
    )
    parser.add_argument(
        "--display_data",
        action="store_true",
        default=True,
        help="显示数据"
    )
    
    args = parser.parse_args()
    
    # 转换参数格式
    params = vars(args)
    policy_path = params.pop("policy_path")
    robot_type = params.pop("robot_type")
    robot_port = params.pop("robot_port")
    robot_id = params.pop("robot_id")
    dataset_repo_id = params.pop("dataset.repo_id")
    num_episodes = params.pop("num_episodes")
    task_description = params.pop("task_description")
    device = params.pop("device")
    display_data = params.pop("display_data")
    
    eval_pi05(
        policy_path=policy_path,
        robot_type=robot_type,
        robot_port=robot_port,
        robot_id=robot_id,
        dataset_repo_id=dataset_repo_id,
        num_episodes=num_episodes,
        task_description=task_description,
        device=device,
        display_data=display_data,
        **params
    )
