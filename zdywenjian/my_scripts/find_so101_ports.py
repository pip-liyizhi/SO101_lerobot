#!/usr/bin/env python3
"""
查找 SO101 端口脚本
帮助找到正确的 Leader 和 Follower 端口
"""

import glob
import serial.tools.list_ports
from pathlib import Path

def find_ports():
    """查找所有可用串口"""
    print("=" * 60)
    print("查找 SO101 串口设备")
    print("=" * 60)
    
    # 方法1: 检查 /dev/tty* 设备
    print("\n方法1: 检查 /dev/tty* 设备")
    linux_ports = []
    for pattern in ["/dev/ttyUSB*", "/dev/ttyACM*", "/dev/tty.usbmodem*"]:
        ports = glob.glob(pattern)
        linux_ports.extend(ports)
    
    if linux_ports:
        print(f"找到 {len(linux_ports)} 个设备:")
        for port in sorted(linux_ports):
            try:
                info = Path(port).stat()
                print(f"  - {port}")
            except:
                pass
    else:
        print("  未找到设备")
    
    # 方法2: 使用 pyserial 列出所有端口
    print("\n方法2: 使用 pyserial 列出所有端口")
    try:
        ports = serial.tools.list_ports.comports()
        if ports:
            print(f"找到 {len(ports)} 个串口:")
            for port in ports:
                print(f"  - {port.device}")
                print(f"    描述: {port.description}")
                print(f"    硬件ID: {port.hwid}")
                print()
        else:
            print("  未找到串口设备")
    except Exception as e:
        print(f"  无法列出端口: {e}")
    
    # 方法3: 尝试连接测试（需要用户确认）
    print("\n方法3: 测试连接（可选）")
    print("  可以尝试连接每个端口来确认哪个是 Leader/Follower")
    
    return linux_ports

def test_connection(port):
    """测试端口连接"""
    try:
        from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
        config = SO101FollowerConfig(port=port, id="test")
        robot = SO101Follower(config)
        robot.connect()
        print(f"✓ {port} 可以连接（可能是 Follower）")
        robot.disconnect()
        return True
    except Exception as e:
        return False

def main():
    ports = find_ports()
    
    print("\n" + "=" * 60)
    print("建议")
    print("=" * 60)
    
    if len(ports) >= 2:
        print(f"\n找到 {len(ports)} 个端口，建议:")
        print(f"  Follower: {ports[0]}")
        print(f"  Leader: {ports[1]}")
        print("\n使用命令:")
        print(f"  lerobot-teleoperate \\")
        print(f"    --robot.type=so101_follower \\")
        print(f"    --robot.port={ports[0]} \\")
        print(f"    --robot.id=my_so101_follower \\")
        print(f"    --teleop.type=so101_leader \\")
        print(f"    --teleop.port={ports[1]} \\")
        print(f"    --teleop.id=my_so101_leader")
    elif len(ports) == 1:
        print(f"\n只找到 1 个端口: {ports[0]}")
        print("可能只有 Follower 连接，或 Leader 未连接")
        print("\n如果只有 Follower，可以:")
        print("1. 只校准 Follower")
        print("2. 使用键盘或其他方式控制（如果支持）")
    else:
        print("\n未找到串口设备")
        print("请检查:")
        print("1. USB 线是否连接")
        print("2. 驱动是否安装")
        print("3. 设备是否上电")

if __name__ == "__main__":
    main()
