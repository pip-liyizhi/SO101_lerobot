#!/usr/bin/env python3
"""
诊断 SO101 从臂 ID=5 电机（wrist_roll）的通信问题
"""

import serial
import time
from pathlib import Path

def check_port(port: str):
    """检查串口是否可访问"""
    print(f"检查串口: {port}")
    try:
        ser = serial.Serial(port, 1000000, timeout=1)
        print(f"  ✓ 串口 {port} 可打开")
        ser.close()
        return True
    except Exception as e:
        print(f"  ✗ 串口 {port} 无法打开: {e}")
        return False

def check_calibration(robot_id: str):
    """检查校准文件"""
    cal_file = Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration" / "robots" / "so101_follower" / f"{robot_id}.json"
    print(f"\n检查校准文件: {cal_file}")
    if cal_file.exists():
        import json
        with open(cal_file) as f:
            cal = json.load(f)
        motors = cal.get('motors', {})
        if motors:
            print(f"  ✓ 校准文件存在，包含 {len(motors)} 个电机")
            if 'wrist_roll' in motors:
                motor_cal = motors['wrist_roll']
                print(f"  ✓ wrist_roll (ID=5) 校准信息:")
                print(f"    - ID: {motor_cal.get('id')}")
                print(f"    - Range: [{motor_cal.get('range_min')}, {motor_cal.get('range_max')}]")
            else:
                print(f"  ⚠ wrist_roll 不在校准文件中")
        else:
            print(f"  ⚠ 校准文件中没有电机配置")
        return True
    else:
        print(f"  ✗ 校准文件不存在")
        return False

def main():
    print("=" * 70)
    print("SO101 从臂 ID=5 电机（wrist_roll）诊断")
    print("=" * 70)
    
    port = "/dev/ttyACM0"
    robot_id = "my_awesome_follower_arm"
    
    # 检查串口
    port_ok = check_port(port)
    
    # 检查校准文件
    cal_ok = check_calibration(robot_id)
    
    print("\n" + "=" * 70)
    print("诊断结果")
    print("=" * 70)
    
    print("\n可能的问题原因：")
    print("1. 硬件问题：")
    print("   - ID=5 的电机（wrist_roll）可能未连接或损坏")
    print("   - 电机可能处于保护状态或错误状态")
    print("   - 通信线路可能有问题")
    
    print("\n2. 配置问题：")
    print("   - 校准文件可能与实际硬件不匹配")
    print("   - 电机 ID 可能配置错误")
    
    print("\n建议的解决步骤：")
    print("1. 物理检查：")
    print("   - 检查 wrist_roll 电机是否已连接")
    print("   - 检查电机电源是否正常")
    print("   - 检查通信线路是否正常")
    
    print("\n2. 尝试重新校准：")
    print("   - 运行: lerobot-calibrate --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=my_awesome_follower_arm")
    print("   - 如果校准过程中也失败，说明是硬件问题")
    
    print("\n3. 检查其他电机：")
    print("   - 尝试只连接前 4 个电机（不连接 wrist_roll），看是否能正常工作")
    
    print("\n4. 使用之前的校准 ID：")
    print("   - 你之前使用的是 'my_so101_follower'，尝试使用那个 ID")
    print("   - 运行: lerobot-teleoperate --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=my_so101_follower ...")

if __name__ == "__main__":
    main()
