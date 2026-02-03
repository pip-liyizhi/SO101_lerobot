#!/usr/bin/env python3
"""
查找 SO101 Leader 和 Follower 端口
当两个 arm 都连接时使用
"""

import glob
import serial.tools.list_ports
import time
from pathlib import Path

def find_all_ports():
    """查找所有可用串口"""
    print("=" * 60)
    print("查找 SO101 Leader 和 Follower 端口")
    print("=" * 60)
    
    # 方法1: 检查 /dev/tty* 设备
    print("\n方法1: 检查 /dev/tty* 设备")
    ports = []
    for pattern in ["/dev/ttyUSB*", "/dev/ttyACM*"]:
        found = glob.glob(pattern)
        ports.extend(found)
    
    ports = sorted(set(ports))
    
    if ports:
        print(f"\n找到 {len(ports)} 个串口设备:")
        for i, port in enumerate(ports, 1):
            try:
                info = Path(port).stat()
                print(f"  {i}. {port}")
            except Exception as e:
                print(f"  {i}. {port} (无法访问: {e})")
    else:
        print("  未找到设备")
        return []
    
    # 方法2: 使用 pyserial 获取详细信息
    print("\n方法2: 详细设备信息")
    try:
        all_ports = serial.tools.list_ports.comports()
        usb_ports = [p for p in all_ports if p.device in ports]
        
        for port in usb_ports:
            print(f"\n  {port.device}:")
            print(f"    描述: {port.description}")
            print(f"    硬件ID: {port.hwid}")
            if port.vid and port.pid:
                print(f"    VID:PID = {port.vid:04X}:{port.pid:04X}")
    except Exception as e:
        print(f"  无法获取详细信息: {e}")
    
    return ports

def test_connection(port, device_type="follower"):
    """测试端口连接"""
    print(f"\n测试 {device_type} 连接: {port}")
    
    try:
        if device_type == "follower":
            from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
            config = SO101FollowerConfig(port=port, id="test")
            robot = SO101Follower(config)
        else:
            from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig
            config = SO101LeaderConfig(port=port, id="test")
            robot = SO101Leader(config)
        
        robot.connect()
        print(f"  ✓ {port} 连接成功（可能是 {device_type}）")
        robot.disconnect()
        return True
    except Exception as e:
        print(f"  ✗ {port} 连接失败: {e}")
        return False

def identify_arms(ports):
    """尝试识别哪个是 Leader，哪个是 Follower"""
    print("\n" + "=" * 60)
    print("尝试识别 Leader 和 Follower")
    print("=" * 60)
    print("\n提示: 这个方法需要连接设备，可能会移动机器人")
    print("如果不确定，请手动拔插测试")
    
    if len(ports) < 2:
        print(f"\n只找到 {len(ports)} 个端口，无法识别")
        return None, None
    
    print("\n方法: 拔插测试")
    print("1. 记录当前端口")
    print(f"   当前端口: {', '.join(ports)}")
    print("\n2. 拔掉 Leader arm 的 USB 线")
    input("   按 Enter 继续（已拔掉 Leader）...")
    
    ports_after_unplug = []
    for pattern in ["/dev/ttyUSB*", "/dev/ttyACM*"]:
        found = glob.glob(pattern)
        ports_after_unplug.extend(found)
    ports_after_unplug = sorted(set(ports_after_unplug))
    
    print(f"\n   拔掉后端口: {', '.join(ports_after_unplug)}")
    
    # 找出消失的端口（可能是 Leader）
    missing_ports = [p for p in ports if p not in ports_after_unplug]
    
    if missing_ports:
        print(f"\n3. 消失的端口（可能是 Leader）: {missing_ports[0]}")
        print("\n4. 重新插上 Leader arm")
        input("   按 Enter 继续（已插上 Leader）...")
        
        ports_after_plug = []
        for pattern in ["/dev/ttyUSB*", "/dev/ttyACM*"]:
            found = glob.glob(pattern)
            ports_after_plug.extend(found)
        ports_after_plug = sorted(set(ports_after_plug))
        
        print(f"\n   插上后端口: {', '.join(ports_after_plug)}")
        
        if missing_ports[0] in ports_after_plug:
            leader_port = missing_ports[0]
            follower_port = [p for p in ports if p != leader_port][0]
            
            print("\n" + "=" * 60)
            print("识别结果")
            print("=" * 60)
            print(f"Follower: {follower_port}")
            print(f"Leader: {leader_port}")
            
            return follower_port, leader_port
    
    print("\n无法自动识别，请手动指定")
    return None, None

def main():
    ports = find_all_ports()
    
    if not ports:
        print("\n✗ 未找到串口设备")
        print("请检查:")
        print("1. USB 线是否连接")
        print("2. 驱动是否安装")
        print("3. 设备是否上电")
        return
    
    if len(ports) == 1:
        print("\n" + "=" * 60)
        print("只找到 1 个端口")
        print("=" * 60)
        print(f"\n端口: {ports[0]}")
        print("\n可能的情况:")
        print("1. 只有一个 arm 连接了")
        print("2. 另一个 arm 使用了不同的端口名")
        print("3. 需要检查 USB 连接")
        print("\n建议:")
        print(f"  1. 先校准找到的设备: {ports[0]}")
        print("  2. 如果 Leader 也连接了，运行拔插测试")
    elif len(ports) >= 2:
        print("\n" + "=" * 60)
        print("找到多个端口")
        print("=" * 60)
        print(f"\n找到 {len(ports)} 个端口:")
        for p in ports:
            print(f"  - {p}")
        
        print("\n建议:")
        print("1. 如果确定哪个是 Leader/Follower，直接使用")
        print("2. 如果不确定，运行识别脚本:")
        print("   python scripts/find_both_arms.py --identify")
        
        # 如果提供 --identify 参数，运行识别
        import sys
        if "--identify" in sys.argv:
            follower, leader = identify_arms(ports)
            if follower and leader:
                print("\n" + "=" * 60)
                print("校准命令")
                print("=" * 60)
                print("\n1. 校准 Follower:")
                print(f"   lerobot-calibrate \\")
                print(f"     --robot.type=so101_follower \\")
                print(f"     --robot.port={follower} \\")
                print(f"     --robot.id=my_so101_follower")
                print("\n2. 校准 Leader:")
                print(f"   lerobot-calibrate \\")
                print(f"     --teleop.type=so101_leader \\")
                print(f"     --teleop.port={leader} \\")
                print(f"     --teleop.id=my_so101_leader")
                print("\n3. 遥操作:")
                print(f"   lerobot-teleoperate \\")
                print(f"     --robot.type=so101_follower \\")
                print(f"     --robot.port={follower} \\")
                print(f"     --robot.id=my_so101_follower \\")
                print(f"     --teleop.type=so101_leader \\")
                print(f"     --teleop.port={leader} \\")
                print(f"     --teleop.id=my_so101_leader")
        else:
            print("\n提示: 如果不确定哪个是 Leader/Follower，运行:")
            print("   python scripts/find_both_arms.py --identify")
            print("\n快速校准（假设端口顺序）:")
            print(f"  Follower: {ports[0]}")
            print(f"  Leader: {ports[1]}")

if __name__ == "__main__":
    main()
