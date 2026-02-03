#!/usr/bin/env python3
"""
SO101 Follower 单独控制脚本
当只有 Follower 连接时使用（无 Leader）
"""

import argparse
import sys
import time
from pathlib import Path

def control_with_keyboard(port, robot_id):
    """使用键盘控制 Follower"""
    print("=" * 60)
    print("SO101 Follower 键盘控制")
    print("=" * 60)
    print(f"端口: {port}")
    print(f"ID: {robot_id}")
    print("\n控制说明:")
    print("  - 使用键盘控制机器人（如果支持）")
    print("  - 或部署模型进行自动控制")
    print("  - 按 Ctrl+C 退出")
    print("=" * 60)
    
    try:
        from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
        
        config = SO101FollowerConfig(
            port=port,
            id=robot_id
        )
        
        robot = SO101Follower(config)
        robot.connect()
        print("\n✓ 机器人已连接")
        
        # 获取初始状态
        obs = robot.get_observation()
        print(f"✓ 获取观察成功")
        print(f"  关节数量: {len(obs.get('state', []))}")
        
        print("\n机器人已就绪，可以:")
        print("1. 部署模型进行自动控制")
        print("2. 使用 lerobot-record 录制数据（如果有其他控制方式）")
        print("\n按 Ctrl+C 退出...")
        
        # 保持连接
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n断开连接...")
        robot.disconnect()
        print("✓ 已断开")
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

def deploy_model(port, robot_id, model_path):
    """部署模型控制"""
    print("=" * 60)
    print("部署模型控制 SO101")
    print("=" * 60)
    print(f"端口: {port}")
    print(f"模型: {model_path}")
    print("\n使用 lerobot-record 命令:")
    print(f"  lerobot-record \\")
    print(f"    --robot.type=so101_follower \\")
    print(f"    --robot.port={port} \\")
    print(f"    --robot.id={robot_id} \\")
    print(f"    --control.policy.path={model_path} \\")
    print(f"    --dataset.repo_id=YOUR_USERNAME/eval_so101 \\")
    print(f"    --dataset.num_episodes=10")

def main():
    parser = argparse.ArgumentParser(description="控制 SO101 Follower（无 Leader）")
    parser.add_argument("--port", type=str, default="/dev/ttyACM0", help="Follower 端口")
    parser.add_argument("--robot-id", type=str, default="my_so101_follower", help="Follower ID")
    parser.add_argument("--model", type=str, help="模型路径（如果部署模型）")
    parser.add_argument("--test-connection", action="store_true", help="只测试连接")
    
    args = parser.parse_args()
    
    if args.model:
        deploy_model(args.port, args.robot_id, args.model)
    elif args.test_connection:
        return control_with_keyboard(args.port, args.robot_id)
    else:
        print("使用方式:")
        print("  测试连接: python scripts/control_so101_follower_only.py --test-connection")
        print("  部署模型: python scripts/control_so101_follower_only.py --model MODEL_PATH")
        return 0

if __name__ == "__main__":
    sys.exit(main())
