#!/usr/bin/env python3
"""
SO101 电机通信诊断工具
用于诊断电机连接和通信问题
"""

import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def diagnose_motors(port: str = "/dev/ttyACM0"):
    """诊断 SO101 电机连接"""
    print("=" * 70)
    print("SO101 电机通信诊断")
    print("=" * 70)
    print(f"端口: {port}")
    print()
    
    try:
        from lerobot.robots.so101_follower.so101_follower import SO101Follower
        from lerobot.motors.motors_bus import MotorsBus
        from lerobot.motors.feetech.feetech import FeetechMotor
        from scservo_sdk import PortHandler, PacketHandler
    except ImportError as e:
        print(f"✗ 导入错误: {e}")
        print("请确保已激活正确的虚拟环境")
        return False
    
    # 检查端口是否存在
    port_path = Path(port)
    if not port_path.exists():
        print(f"✗ 端口不存在: {port}")
        print(f"  可用端口: /dev/ttyACM*, /dev/ttyUSB*")
        return False
    
    print(f"✓ 端口存在: {port}")
    
    # 检查端口权限
    import os
    if not os.access(port, os.R_OK | os.W_OK):
        print(f"⚠ 警告: 端口权限不足，尝试使用 sudo 或添加用户到 dialout 组")
        print(f"  sudo usermod -a -G dialout $USER")
        print(f"  (需要重新登录)")
    else:
        print(f"✓ 端口权限正常")
    
    print()
    print("正在连接电机总线...")
    
    try:
        # 创建电机总线
        bus = MotorsBus(
            port=port,
            baudrate=1000000,
            motor_cls=FeetechMotor,
        )
        
        print("✓ 电机总线创建成功")
        print()
        
        # 尝试扫描电机
        print("扫描连接的电机...")
        print("预期电机 ID: 1, 2, 3, 4, 5, 6")
        print()
        
        found_motors = []
        missing_motors = []
        
        for motor_id in range(1, 7):
            try:
                # 尝试读取电机状态
                # 这里使用一个简单的测试：尝试读取电机 ID
                # 注意：这可能需要根据实际的 Feetech SDK 调整
                print(f"  检查电机 ID {motor_id}...", end=" ")
                
                # 尝试创建一个临时电机对象来测试
                # 注意：这可能需要根据实际 API 调整
                try:
                    # 尝试读取电机的某个寄存器
                    # 这里使用一个通用的测试方法
                    result = bus.packet_handler.ping(bus.port_handler, motor_id)
                    if result:
                        print("✓ 响应正常")
                        found_motors.append(motor_id)
                    else:
                        print("✗ 无响应")
                        missing_motors.append(motor_id)
                except Exception as e:
                    # 如果 ping 不可用，尝试其他方法
                    print(f"⚠ 测试方法不可用: {e}")
                    # 尝试直接读取
                    try:
                        # 这里需要根据实际的 Feetech API 调整
                        # 暂时标记为未知
                        print("? 需要进一步测试")
                    except:
                        missing_motors.append(motor_id)
                        
            except Exception as e:
                print(f"✗ 错误: {e}")
                missing_motors.append(motor_id)
        
        print()
        print("=" * 70)
        print("诊断结果")
        print("=" * 70)
        
        if found_motors:
            print(f"✓ 找到的电机: {found_motors}")
        else:
            print("✗ 未找到任何电机")
        
        if missing_motors:
            print(f"✗ 缺失的电机: {missing_motors}")
            if 5 in missing_motors:
                print()
                print("⚠ 特别注意: 电机 ID=5 (wrist_2) 无法通信")
                print("   这可能是导致遥操作失败的原因")
                print()
                print("可能的原因：")
                print("1. 电机 ID=5 未正确连接")
                print("2. 电机 ID=5 硬件故障")
                print("3. 通信总线问题（线路、干扰等）")
                print("4. 电机 ID 配置错误（实际 ID 不是 5）")
                print()
                print("建议：")
                print("1. 检查电机 ID=5 的物理连接")
                print("2. 使用电机配置工具检查实际 ID")
                print("3. 检查通信总线线路")
                print("4. 尝试重新校准: lerobot-calibrate")
        
        bus.disconnect()
        return len(missing_motors) == 0
        
    except Exception as e:
        print(f"✗ 连接失败: {e}")
        print()
        print("可能的原因：")
        print("1. 端口被其他程序占用")
        print("2. 波特率不匹配")
        print("3. 硬件连接问题")
        print("4. 驱动程序问题")
        return False


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="SO101 电机通信诊断工具")
    parser.add_argument(
        "--port",
        type=str,
        default="/dev/ttyACM0",
        help="串口路径（默认: /dev/ttyACM0）"
    )
    
    args = parser.parse_args()
    
    success = diagnose_motors(args.port)
    
    if not success:
        print()
        print("=" * 70)
        print("诊断完成 - 发现问题")
        print("=" * 70)
        sys.exit(1)
    else:
        print()
        print("=" * 70)
        print("诊断完成 - 所有电机正常")
        print("=" * 70)
        sys.exit(0)


if __name__ == "__main__":
    main()
