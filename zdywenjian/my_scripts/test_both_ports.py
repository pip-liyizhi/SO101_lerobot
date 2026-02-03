#!/usr/bin/env python3
"""
测试两个端口，确认哪个是 Leader，哪个是 Follower
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.robots.so101_follower.so101_follower import SO101Follower
    from lerobot.robots.so101_follower.config_so101_follower import SO101FollowerConfig
    from lerobot.teleoperators.so101_leader.so101_leader import SO101Leader
    from lerobot.teleoperators.so101_leader.config_so101_leader import SO101LeaderConfig
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    sys.exit(1)


def test_port(port, device_type="unknown", use_calibration=True):
    """测试端口"""
    print(f"\n测试 {device_type} 端口: {port}")
    print("-" * 60)
    
    try:
        if device_type == "follower":
            config = SO101FollowerConfig(port=port, id="my_so101_follower" if use_calibration else "test_follower")
            device = SO101Follower(config)
        else:
            config = SO101LeaderConfig(port=port, id="my_so101_leader" if use_calibration else "test_leader")
            device = SO101Leader(config)
        
        device.connect(calibrate=False)
        print(f"  ✓ {device_type} 连接成功")
        
        # 测试读取
        for i in range(3):
            try:
                action = device.get_action() if device_type == "leader" else device.get_observation()
                motor_keys = [k for k in action.keys() if k.endswith('.pos')]
                print(f"  ✓ 读取成功 ({i+1}/3) - 找到 {len(motor_keys)} 个关节")
                time.sleep(0.1)
            except Exception as e:
                print(f"  ✗ 读取失败 ({i+1}/3): {e}")
                return False
        
        device.disconnect()
        print(f"  ✓ {device_type} 断开成功")
        return True
        
    except Exception as e:
        print(f"  ✗ {device_type} 测试失败: {e}")
        return False


def main():
    print("=" * 60)
    print("测试两个端口，确认设备类型")
    print("=" * 60)
    
    port1 = "/dev/ttyACM0"
    port2 = "/dev/ttyACM1"
    
    # 测试端口 1 作为 Follower
    print(f"\n【测试 1】端口 {port1} 作为 Follower")
    port1_is_follower = test_port(port1, "follower")
    
    # 测试端口 1 作为 Leader
    print(f"\n【测试 2】端口 {port1} 作为 Leader")
    port1_is_leader = test_port(port1, "leader")
    
    # 测试端口 2 作为 Follower
    print(f"\n【测试 3】端口 {port2} 作为 Follower")
    port2_is_follower = test_port(port2, "follower")
    
    # 测试端口 2 作为 Leader
    print(f"\n【测试 4】端口 {port2} 作为 Leader")
    port2_is_leader = test_port(port2, "leader")
    
    # 总结
    print("\n" + "=" * 60)
    print("测试结果总结")
    print("=" * 60)
    
    print(f"\n端口 {port1}:")
    print(f"  作为 Follower: {'✓' if port1_is_follower else '✗'}")
    print(f"  作为 Leader: {'✓' if port1_is_leader else '✗'}")
    
    print(f"\n端口 {port2}:")
    print(f"  作为 Follower: {'✓' if port2_is_follower else '✗'}")
    print(f"  作为 Leader: {'✓' if port2_is_leader else '✗'}")
    
    # 推荐配置
    print("\n" + "=" * 60)
    print("推荐配置")
    print("=" * 60)
    
    if port1_is_follower and port2_is_leader:
        print(f"\n✅ 推荐配置:")
        print(f"  Follower: {port1}")
        print(f"  Leader: {port2}")
        print(f"\n命令:")
        print(f"  lerobot-teleoperate \\")
        print(f"      --robot.type=so101_follower \\")
        print(f"      --robot.port={port1} \\")
        print(f"      --robot.id=my_so101_follower \\")
        print(f"      --teleop.type=so101_leader \\")
        print(f"      --teleop.port={port2} \\")
        print(f"      --teleop.id=my_so101_leader \\")
        print(f"      --fps=20")
    elif port2_is_follower and port1_is_leader:
        print(f"\n✅ 推荐配置:")
        print(f"  Follower: {port2}")
        print(f"  Leader: {port1}")
        print(f"\n命令:")
        print(f"  lerobot-teleoperate \\")
        print(f"      --robot.type=so101_follower \\")
        print(f"      --robot.port={port2} \\")
        print(f"      --robot.id=my_so101_follower \\")
        print(f"      --teleop.type=so101_leader \\")
        print(f"      --teleop.port={port1} \\")
        print(f"      --teleop.id=my_so101_leader \\")
        print(f"      --fps=20")
    else:
        print("\n⚠️  无法确定最佳配置，请手动测试")


if __name__ == "__main__":
    main()
