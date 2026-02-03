#!/usr/bin/env python3
"""
快速启动 SO101 Leader-Follower 遥操作
"""

import sys
import subprocess
from pathlib import Path

def find_ports():
    """查找可用的串口"""
    import glob
    
    ports = []
    for pattern in ['/dev/ttyACM*', '/dev/ttyUSB*']:
        ports.extend(glob.glob(pattern))
    
    return sorted(ports)

def main():
    print("=" * 60)
    print("SO101 Leader-Follower 遥操作启动")
    print("=" * 60)
    
    # 查找端口
    print("\n查找可用串口...")
    ports = find_ports()
    
    if len(ports) < 2:
        print(f"\n⚠️  只找到 {len(ports)} 个端口:")
        for p in ports:
            print(f"  - {p}")
        print("\n需要至少 2 个端口（Leader 和 Follower）")
        print("请检查硬件连接。")
        return 1
    
    print(f"\n找到 {len(ports)} 个端口:")
    for i, p in enumerate(ports, 1):
        print(f"  {i}. {p}")
    
    # 选择端口
    print("\n请选择端口:")
    try:
        follower_idx = int(input("Follower 端口编号 (1-{}): ".format(len(ports)))) - 1
        leader_idx = int(input("Leader 端口编号 (1-{}): ".format(len(ports)))) - 1
        
        if follower_idx == leader_idx:
            print("❌ Follower 和 Leader 不能使用同一个端口！")
            return 1
        
        follower_port = ports[follower_idx]
        leader_port = ports[leader_idx]
        
    except (ValueError, IndexError):
        print("❌ 无效的选择")
        return 1
    
    # 输入 ID
    print("\n请输入校准 ID:")
    follower_id = input("Follower ID (默认: my_so101_follower): ").strip() or "my_so101_follower"
    leader_id = input("Leader ID (默认: my_so101_leader): ").strip() or "my_so101_leader"
    
    # 显示配置
    print("\n" + "=" * 60)
    print("配置确认")
    print("=" * 60)
    print(f"Follower:")
    print(f"  端口: {follower_port}")
    print(f"  ID: {follower_id}")
    print(f"\nLeader:")
    print(f"  端口: {leader_port}")
    print(f"  ID: {leader_id}")
    
    confirm = input("\n确认启动遥操作? (y/n): ").strip().lower()
    if confirm != 'y':
        print("已取消")
        return 0
    
    # 构建命令
    cmd = [
        "lerobot-teleoperate",
        "--robot.type=so101_follower",
        f"--robot.port={follower_port}",
        f"--robot.id={follower_id}",
        "--teleop.type=so101_leader",
        f"--teleop.port={leader_port}",
        f"--teleop.id={leader_id}",
        "--display_data=true"
    ]
    
    print("\n" + "=" * 60)
    print("启动遥操作...")
    print("=" * 60)
    print(f"\n命令: {' '.join(cmd)}")
    print("\n提示:")
    print("  - 手动移动 Leader arm，Follower 会跟随")
    print("  - 按 Ctrl+C 退出")
    print("\n" + "-" * 60 + "\n")
    
    # 执行命令
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n\n遥操作已停止")
    except subprocess.CalledProcessError as e:
        print(f"\n❌ 错误: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
