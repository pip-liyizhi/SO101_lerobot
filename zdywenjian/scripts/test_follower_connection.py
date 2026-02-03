#!/usr/bin/env python3
"""
测试 Follower arm 连接和通信
"""

import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.robots.so101_follower.so101_follower import SO101Follower
    from lerobot.robots.so101_follower.config_so101_follower import SO101FollowerConfig
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保已激活虚拟环境: source venv/bin/activate")
    sys.exit(1)


def test_connection(port: str, robot_id: str, num_tests: int = 10):
    """测试 Follower 连接"""
    print("=" * 60)
    print("Follower Arm 连接测试")
    print("=" * 60)
    print(f"\n端口: {port}")
    print(f"ID: {robot_id}")
    print(f"测试次数: {num_tests}\n")
    
    try:
        # 创建配置
        config = SO101FollowerConfig(port=port, id=robot_id)
        
        # 连接
        print("1. 连接 Follower...")
        robot = SO101Follower(config)
        robot.connect(calibrate=False)
        print("   ✓ 连接成功\n")
        
        # 测试读取位置
        print("2. 测试读取关节位置...")
        success_count = 0
        fail_count = 0
        
        for i in range(num_tests):
            try:
                start = time.perf_counter()
                obs = robot.get_observation()
                dt_ms = (time.perf_counter() - start) * 1e3
                
                # 检查是否包含所有关节
                motor_keys = [k for k in obs.keys() if k.endswith('.pos')]
                if len(motor_keys) == 6:
                    success_count += 1
                    print(f"   [{i+1}/{num_tests}] ✓ 成功 ({dt_ms:.1f}ms) - 找到 {len(motor_keys)} 个关节")
                else:
                    fail_count += 1
                    print(f"   [{i+1}/{num_tests}] ✗ 部分成功 - 只找到 {len(motor_keys)} 个关节")
                
                time.sleep(0.1)  # 100ms 间隔
                
            except Exception as e:
                fail_count += 1
                print(f"   [{i+1}/{num_tests}] ✗ 失败: {e}")
                time.sleep(0.1)
        
        print(f"\n   成功: {success_count}/{num_tests}")
        print(f"   失败: {fail_count}/{num_tests}")
        
        if success_count == num_tests:
            print("\n   ✅ 所有测试通过！")
        elif success_count > 0:
            print("\n   ⚠️  部分测试通过，通信可能不稳定")
        else:
            print("\n   ❌ 所有测试失败，连接有问题")
        
        # 测试写入位置（保持当前位置）
        print("\n3. 测试写入关节位置...")
        try:
            current_obs = robot.get_observation()
            current_pos = {k: v for k, v in current_obs.items() if k.endswith('.pos')}
            
            # 发送当前位置（保持不动）
            result = robot.send_action(current_pos)
            print(f"   ✓ 写入成功 - {len(result)} 个关节")
        except Exception as e:
            print(f"   ✗ 写入失败: {e}")
        
        # 断开连接
        print("\n4. 断开连接...")
        robot.disconnect()
        print("   ✓ 已断开\n")
        
        # 总结
        print("=" * 60)
        if success_count == num_tests:
            print("✅ 测试通过！Follower arm 连接正常")
            print("\n可以尝试启动遥操作:")
            print(f"   lerobot-teleoperate \\")
            print(f"       --robot.type=so101_follower \\")
            print(f"       --robot.port={port} \\")
            print(f"       --robot.id={robot_id} \\")
            print(f"       --teleop.type=so101_leader \\")
            print(f"       --teleop.port=/dev/ttyACM1 \\")
            print(f"       --teleop.id=my_so101_leader")
        else:
            print("❌ 测试失败！请检查:")
            print("   1. 电源是否连接")
            print("   2. USB 线是否牢固")
            print("   3. 串口权限是否正确")
            print("   4. 是否有其他程序占用端口")
        print("=" * 60)
        
        return success_count == num_tests
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        
        print("\n" + "=" * 60)
        print("故障排查建议:")
        print("=" * 60)
        print("1. 检查电源连接")
        print("2. 检查 USB 线连接")
        print("3. 检查串口权限: ls -l /dev/ttyACM0")
        print("4. 检查端口占用: lsof /dev/ttyACM0")
        print("5. 尝试重新连接硬件")
        print("=" * 60)
        
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="测试 Follower arm 连接")
    parser.add_argument("--port", type=str, default="/dev/ttyACM0", help="Follower 端口")
    parser.add_argument("--id", type=str, default="my_so101_follower", help="校准 ID")
    parser.add_argument("--num-tests", type=int, default=10, help="测试次数")
    
    args = parser.parse_args()
    
    success = test_connection(args.port, args.id, args.num_tests)
    sys.exit(0 if success else 1)
