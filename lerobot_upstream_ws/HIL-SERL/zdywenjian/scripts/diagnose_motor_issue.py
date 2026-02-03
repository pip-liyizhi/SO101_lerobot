#!/usr/bin/env python3
"""
诊断 SO101 电机连接问题
检查哪些电机已连接，哪些缺失
"""

import sys
import argparse

def diagnose_motors(port, device_type="follower"):
    """诊断电机连接"""
    print("=" * 60)
    print(f"诊断 {device_type.upper()} 电机连接")
    print("=" * 60)
    print(f"端口: {port}")
    
    try:
        if device_type == "follower":
            from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
            config = SO101FollowerConfig(port=port, id="diagnosis")
            device = SO101Follower(config)
        else:
            from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig
            config = SO101LeaderConfig(port=port, id="diagnosis")
            device = SO101Leader(config)
        
        print("\n尝试连接并读取电机...")
        device.connect()
        
        # 尝试读取电机信息
        try:
            motors = device.bus.motors
            print(f"\n✓ 连接成功")
            print(f"找到 {len(motors)} 个电机:")
            
            for motor_name, motor in motors.items():
                print(f"  - {motor_name}: ID={motor.id}, Model={motor.model_number}")
            
            # 检查缺失的 ID
            found_ids = {motor.id for motor in motors.values()}
            expected_ids = {1, 2, 3, 4, 5, 6}
            missing_ids = expected_ids - found_ids
            
            if missing_ids:
                print(f"\n⚠ 缺失的电机 ID: {sorted(missing_ids)}")
                print("\n可能的原因:")
                print("1. 电机未连接（检查物理连接）")
                print("2. 电机 ID 配置错误（ID 应该是 2）")
                print("3. 电机故障")
                print("4. 总线连接问题")
                print("\n解决方案:")
                print("1. 检查 ID 为 2 的电机是否已连接")
                print("2. 检查电机的物理连接")
                print("3. 重新配置电机 ID（如果需要）")
                print("4. 尝试重启电源")
            else:
                print("\n✓ 所有电机都已找到！")
            
            device.disconnect()
            return True
            
        except Exception as e:
            print(f"\n✗ 读取电机信息失败: {e}")
            device.disconnect()
            return False
            
    except Exception as e:
        print(f"\n✗ 连接失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def scan_all_ids(port):
    """扫描所有可能的电机 ID"""
    print("\n" + "=" * 60)
    print("扫描所有可能的电机 ID")
    print("=" * 60)
    print(f"端口: {port}")
    print("\n正在扫描...")
    
    try:
        from lerobot.motors.feetech.feetech import FeetechMotorsBus
        from lerobot.motors.motors_bus import MotorsBusConfig
        
        config = MotorsBusConfig(port=port, baudrate=1000000)
        bus = FeetechMotorsBus(config)
        
        # 尝试连接
        bus.port_handler.openPort()
        bus.port_handler.setBaudRate(1000000)
        
        # 扫描 ID 1-20
        found_motors = {}
        print("\n扫描电机 ID (1-20)...")
        
        for motor_id in range(1, 21):
            try:
                # 尝试读取电机信息
                model = bus.read("Model_Number", motor_id)
                if model is not None:
                    found_motors[motor_id] = model
                    print(f"  ✓ ID {motor_id}: Model {model}")
            except:
                pass
        
        bus.port_handler.closePort()
        
        if found_motors:
            print(f"\n✓ 找到 {len(found_motors)} 个电机:")
            for motor_id, model in sorted(found_motors.items()):
                print(f"  - ID {motor_id}: Model {model}")
            
            # 检查是否有 ID 不连续
            ids = sorted(found_motors.keys())
            expected_so101 = [1, 2, 3, 4, 5, 6]
            missing = [i for i in expected_so101 if i not in ids]
            
            if missing:
                print(f"\n⚠ SO101 期望的 ID {expected_so101} 中缺失: {missing}")
                if len(ids) == 5:
                    print("\n可能的情况:")
                    print(f"  1. 电机实际 ID 不是 2，可能是其他 ID（如 {[i for i in ids if i not in expected_so101]}）")
                    print(f"  2. 电机 ID 需要重新配置为 2")
        else:
            print("\n✗ 未找到任何电机")
            print("\n请检查:")
            print("1. 端口是否正确")
            print("2. 波特率是否正确（默认 1000000）")
            print("3. 电机是否上电")
            print("4. 总线连接是否正确")
        
        return found_motors
        
    except Exception as e:
        print(f"\n✗ 扫描失败: {e}")
        import traceback
        traceback.print_exc()
        return {}

def main():
    parser = argparse.ArgumentParser(description="诊断 SO101 电机连接问题")
    parser.add_argument("--port", type=str, required=True, help="串口端口")
    parser.add_argument("--type", type=str, default="follower", choices=["follower", "leader"], help="设备类型")
    parser.add_argument("--scan", action="store_true", help="扫描所有可能的电机 ID")
    
    args = parser.parse_args()
    
    if args.scan:
        scan_all_ids(args.port)
    else:
        diagnose_motors(args.port, args.type)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
