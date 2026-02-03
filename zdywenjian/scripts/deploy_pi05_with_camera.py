#!/usr/bin/env python3
"""
Pi 0.5 推理部署脚本 - 结合摄像头和从臂
使用 lerobot-record 命令进行推理部署
"""

import sys
import subprocess
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "lerobot"))


def deploy_pi05(
    policy_path: str,
    robot_type: str = "so101_follower",
    robot_port: str = "/dev/ttyACM0",
    robot_id: str = "my_so101_follower",
    camera_index: int = 0,
    camera_width: int = 640,
    camera_height: int = 480,
    camera_fps: int = 30,
    task_description: str = "Pick up the block",
    dataset_repo_id: str = None,
    num_episodes: int = 1,
    device: str = "cuda",
    display_data: bool = True,
    frequency: float = 10.0
):
    """
    部署 Pi 0.5 模型进行推理
    
    Args:
        policy_path: 模型路径（如 "lerobot/pi05_base"）
        robot_type: 机器人类型
        robot_port: 机器人端口
        robot_id: 机器人校准 ID
        camera_index: 摄像头索引
        camera_width: 摄像头宽度
        camera_height: 摄像头高度
        camera_fps: 摄像头帧率
        task_description: 任务描述
        dataset_repo_id: 数据集仓库 ID（可选，用于保存推理结果）
        num_episodes: 推理回合数
        device: 设备类型（cuda/cpu）
        display_data: 是否显示数据
        frequency: 控制频率 (Hz)
    """
    
    print("=" * 70)
    print("Pi 0.5 推理部署 - 摄像头 + 从臂")
    print("=" * 70)
    print(f"模型路径: {policy_path}")
    print(f"机器人类型: {robot_type}")
    print(f"机器人端口: {robot_port}")
    print(f"机器人 ID: {robot_id}")
    print(f"摄像头: 索引 {camera_index}, {camera_width}x{camera_height} @ {camera_fps}fps")
    print(f"任务描述: {task_description}")
    print(f"设备: {device}")
    print(f"控制频率: {frequency} Hz")
    if dataset_repo_id:
        print(f"保存结果到: {dataset_repo_id} ({num_episodes} 回合)")
    print("=" * 70)
    
    # 构建 lerobot-record 命令
    cmd = ["lerobot-record"]
    
    # 机器人配置
    cmd.extend([
        f"--robot.type={robot_type}",
        f"--robot.port={robot_port}",
        f"--robot.id={robot_id}",
    ])
    
    # 摄像头配置
    cameras_config = f"{{front: {{type: opencv, index_or_path: {camera_index}, width: {camera_width}, height: {camera_height}, fps: {camera_fps}}}}}"
    cmd.append(f"--robot.cameras={cameras_config}")
    
    # 策略配置（使用 --policy.path 指定模型路径，会自动推断类型和设置 pretrained_path）
    cmd.extend([
        f"--policy.path={policy_path}",
        f"--policy.device={device}",
    ])
    
    # 数据集配置
    # 使用 dataset.fps 控制频率
    cmd.append(f"--dataset.fps={int(frequency)}")
    
    # dataset.repo_id 是必需的（即使不保存数据）
    # 如果未指定，使用临时 repo_id 和本地存储
    if dataset_repo_id:
        cmd.extend([
            f"--dataset.repo_id={dataset_repo_id}",
            f"--dataset.num_episodes={num_episodes}",
        ])
    else:
        # 使用临时本地数据集（不推送到 HF）
        import tempfile
        temp_root = tempfile.mkdtemp(prefix='pi05_inference_')
        cmd.extend([
            f"--dataset.repo_id=temp/pi05_inference",
            f"--dataset.root={temp_root}",
            f"--dataset.num_episodes=1",  # 只运行一个回合（无限循环）
        ])
        print(f"使用临时数据集存储: {temp_root}")
    
    # 任务描述
    if task_description:
        cmd.append(f"--dataset.single_task={task_description}")
    
    # 显示配置
    cmd.append(f"--display_data={'true' if display_data else 'false'}")
    
    print("\n执行命令:")
    print(" ".join(cmd))
    print("\n" + "=" * 70)
    print("提示: 按 Ctrl+C 停止推理")
    print("=" * 70 + "\n")
    
    # 执行命令
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 推理完成！")
        if dataset_repo_id:
            print(f"结果已保存到: {dataset_repo_id}")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 推理失败: {e}")
        raise
    except KeyboardInterrupt:
        print("\n\n推理已停止")


def main():
    parser = argparse.ArgumentParser(
        description="部署 Pi 0.5 模型进行推理（摄像头 + 从臂）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基本推理（不保存结果）
  python my_scripts/deploy_pi05_with_camera.py \\
      --robot_port /dev/ttyACM0 \\
      --robot_id my_so101_follower \\
      --task_description "Pick up the red block"

  # 保存推理结果
  python my_scripts/deploy_pi05_with_camera.py \\
      --robot_port /dev/ttyACM0 \\
      --robot_id my_so101_follower \\
      --dataset_repo_id YOUR_USERNAME/pi05_inference \\
      --num_episodes 5 \\
      --task_description "Pick up the red block"
        """
    )
    
    parser.add_argument(
        "--policy_path",
        type=str,
        default="lerobot/pi05_base",
        help="模型路径（默认: lerobot/pi05_base）"
    )
    parser.add_argument(
        "--robot_type",
        type=str,
        default="so101_follower",
        help="机器人类型（默认: so101_follower）"
    )
    parser.add_argument(
        "--robot_port",
        type=str,
        default="/dev/ttyACM0",
        help="机器人端口（默认: /dev/ttyACM0）"
    )
    parser.add_argument(
        "--robot_id",
        type=str,
        default="my_so101_follower",
        help="机器人校准 ID（默认: my_so101_follower）"
    )
    parser.add_argument(
        "--camera_index",
        type=int,
        default=0,
        help="摄像头索引（默认: 0）"
    )
    parser.add_argument(
        "--camera_width",
        type=int,
        default=640,
        help="摄像头宽度（默认: 640）"
    )
    parser.add_argument(
        "--camera_height",
        type=int,
        default=480,
        help="摄像头高度（默认: 480）"
    )
    parser.add_argument(
        "--camera_fps",
        type=int,
        default=30,
        help="摄像头帧率（默认: 30）"
    )
    parser.add_argument(
        "--task_description",
        type=str,
        default="Pick up the block",
        help="任务描述（默认: 'Pick up the block'）"
    )
    parser.add_argument(
        "--dataset_repo_id",
        type=str,
        default=None,
        help="数据集仓库 ID（可选，用于保存推理结果）"
    )
    parser.add_argument(
        "--num_episodes",
        type=int,
        default=1,
        help="推理回合数（默认: 1，仅在指定 dataset_repo_id 时有效）"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型（默认: cuda）"
    )
    parser.add_argument(
        "--display_data",
        action="store_true",
        default=True,
        help="显示数据（默认: True）"
    )
    parser.add_argument(
        "--no_display",
        action="store_true",
        help="不显示数据"
    )
    parser.add_argument(
        "--frequency",
        type=float,
        default=10.0,
        help="控制频率 Hz（默认: 10.0）"
    )
    
    args = parser.parse_args()
    
    # 处理显示选项
    display_data = not args.no_display if args.no_display else args.display_data
    
    deploy_pi05(
        policy_path=args.policy_path,
        robot_type=args.robot_type,
        robot_port=args.robot_port,
        robot_id=args.robot_id,
        camera_index=args.camera_index,
        camera_width=args.camera_width,
        camera_height=args.camera_height,
        camera_fps=args.camera_fps,
        task_description=args.task_description,
        dataset_repo_id=args.dataset_repo_id,
        num_episodes=args.num_episodes,
        device=args.device,
        display_data=display_data,
        frequency=args.frequency
    )


if __name__ == "__main__":
    main()
