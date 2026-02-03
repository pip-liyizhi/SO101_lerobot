#!/usr/bin/env python3
"""
SO101 平台完整设置脚本
用于配置和纠正 SO101 arm 平台
"""

import argparse
import sys
from pathlib import Path

def setup_ports():
    """设置串口权限"""
    print("=" * 60)
    print("设置串口权限")
    print("=" * 60)
    
    import glob
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
    
    if not ports:
        print("\n⚠ 未找到串口设备")
        print("请:")
        print("1. 连接 USB 转串口适配器")
        print("2. 检查驱动是否安装")
        print("3. 运行: ls -l /dev/ttyUSB*")
        return False
    
    print(f"\n找到 {len(ports)} 个串口设备:")
    for port in sorted(ports):
        print(f"  - {port}")
    
    print("\n提示: 如果权限不足，运行:")
    print("  sudo usermod -a -G dialout $USER")
    print("  然后重新登录")
    
    return True

def calibrate_follower(port, robot_id):
    """校准 Follower"""
    print("\n" + "=" * 60)
    print("校准 SO101 Follower")
    print("=" * 60)
    
    print(f"\n端口: {port}")
    print(f"ID: {robot_id}")
    print("\n重要提示:")
    print("1. 确保机器人处于零位姿态")
    print("2. 所有电机已正确连接")
    print("3. 电源已连接")
    print("\n运行校准命令:")
    print(f"  lerobot-calibrate \\")
    print(f"    --robot.type=so101_follower \\")
    print(f"    --robot.port={port} \\")
    print(f"    --robot.id={robot_id}")

def calibrate_leader(port, leader_id):
    """校准 Leader"""
    print("\n" + "=" * 60)
    print("校准 SO101 Leader")
    print("=" * 60)
    
    print(f"\n端口: {port}")
    print(f"ID: {leader_id}")
    print("\n运行校准命令:")
    print(f"  lerobot-calibrate \\")
    print(f"    --teleop.type=so101_leader \\")
    print(f"    --teleop.port={port} \\")
    print(f"    --teleop.id={leader_id}")

def test_teleoperation(follower_port, follower_id, leader_port, leader_id):
    """测试遥操作"""
    print("\n" + "=" * 60)
    print("测试遥操作")
    print("=" * 60)
    
    print("\n运行测试命令:")
    print(f"  lerobot-teleoperate \\")
    print(f"    --robot.type=so101_follower \\")
    print(f"    --robot.port={follower_port} \\")
    print(f"    --robot.id={follower_id} \\")
    print(f"    --teleop.type=so101_leader \\")
    print(f"    --teleop.port={leader_port} \\")
    print(f"    --teleop.id={leader_id}")

def generate_quick_commands(follower_port, follower_id, leader_port, leader_id):
    """生成快速命令脚本"""
    print("\n" + "=" * 60)
    print("生成快速命令脚本")
    print("=" * 60)
    
    script = f"""#!/bin/bash
# SO101 快速命令脚本
# 根据你的配置自动生成

# 设置变量
FOLLOWER_PORT="{follower_port}"
FOLLOWER_ID="{follower_id}"
LEADER_PORT="{leader_port}"
LEADER_ID="{leader_id}"

# 遥操作
teleoperate() {{
    lerobot-teleoperate \\
        --robot.type=so101_follower \\
        --robot.port=$FOLLOWER_PORT \\
        --robot.id=$FOLLOWER_ID \\
        --teleop.type=so101_leader \\
        --teleop.port=$LEADER_PORT \\
        --teleop.id=$LEADER_ID
}}

# 录制数据
record() {{
    lerobot-record \\
        --robot.type=so101_follower \\
        --robot.port=$FOLLOWER_PORT \\
        --robot.id=$FOLLOWER_ID \\
        --teleop.type=so101_leader \\
        --teleop.port=$LEADER_PORT \\
        --teleop.id=$LEADER_ID \\
        --dataset.repo_id=${{HF_USER}}/so101_dataset \\
        --dataset.num_episodes=50 \\
        --dataset.single_task="Pick up the block"
}}

# 评估模型
eval_model() {{
    lerobot-record \\
        --robot.type=so101_follower \\
        --robot.port=$FOLLOWER_PORT \\
        --robot.id=$FOLLOWER_ID \\
        --control.policy.path=$1 \\
        --dataset.repo_id=${{HF_USER}}/eval_so101 \\
        --dataset.num_episodes=10 \\
        --dataset.single_task="Pick up the block"
}}

# 使用示例:
# source so101_commands.sh
# teleoperate
# record
# eval_model lerobot/pi05_base
"""
    
    script_file = Path("so101_commands.sh")
    script_file.write_text(script)
    script_file.chmod(0o755)
    
    print(f"\n✓ 快速命令脚本已保存到: {script_file}")
    print("  使用: source so101_commands.sh")

def main():
    parser = argparse.ArgumentParser(description="SO101 平台设置")
    parser.add_argument("--follower-port", type=str, help="Follower 端口 (如 /dev/ttyUSB0)")
    parser.add_argument("--follower-id", type=str, default="my_so101_follower", help="Follower ID")
    parser.add_argument("--leader-port", type=str, help="Leader 端口 (如 /dev/ttyUSB1)")
    parser.add_argument("--leader-id", type=str, default="my_so101_leader", help="Leader ID")
    parser.add_argument("--auto-detect", action="store_true", help="自动检测端口")
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("SO101 平台设置向导")
    print("=" * 60)
    
    # 检查串口
    if not setup_ports():
        return 1
    
    # 自动检测或使用提供的端口
    if args.auto_detect:
        import glob
        ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
        if len(ports) >= 2:
            args.follower_port = ports[0]
            args.leader_port = ports[1]
            print(f"\n自动检测到端口:")
            print(f"  Follower: {args.follower_port}")
            print(f"  Leader: {args.leader_port}")
        elif len(ports) == 1:
            args.follower_port = ports[0]
            print(f"\n只找到一个端口，假设为 Follower: {args.follower_port}")
            print("请手动指定 Leader 端口: --leader-port=/dev/ttyUSB1")
    
    if not args.follower_port:
        print("\n请提供 Follower 端口:")
        print("  python scripts/setup_so101.py --follower-port=/dev/ttyUSB0 --leader-port=/dev/ttyUSB1")
        return 1
    
    # 显示配置
    print("\n" + "=" * 60)
    print("当前配置")
    print("=" * 60)
    print(f"Follower 端口: {args.follower_port}")
    print(f"Follower ID: {args.follower_id}")
    if args.leader_port:
        print(f"Leader 端口: {args.leader_port}")
        print(f"Leader ID: {args.leader_id}")
    
    # 生成校准命令
    calibrate_follower(args.follower_port, args.follower_id)
    
    if args.leader_port:
        calibrate_leader(args.leader_port, args.leader_id)
        test_teleoperation(args.follower_port, args.follower_id, args.leader_port, args.leader_id)
        generate_quick_commands(args.follower_port, args.follower_id, args.leader_port, args.leader_id)
    
    print("\n" + "=" * 60)
    print("设置完成")
    print("=" * 60)
    print("\n下一步:")
    print("1. 运行校准命令（见上方）")
    print("2. 测试遥操作")
    print("3. 开始使用平台")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
