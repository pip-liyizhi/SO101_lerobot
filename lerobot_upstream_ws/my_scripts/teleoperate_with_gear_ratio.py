#!/usr/bin/env python3
"""
带减速比补偿的遥操作脚本
解决 SO101 主从机械臂减速比不匹配问题
"""

import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.robots.so101_follower.so101_follower import SO101Follower, SO101FollowerConfig
    from lerobot.teleoperators.so101_leader.so101_leader import SO101Leader, SO101LeaderConfig
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保已激活虚拟环境: source venv/bin/activate")
    sys.exit(1)


# SO101 减速比配置
# Leader 减速比
LEADER_GEAR_RATIOS = {
    "shoulder_pan": 191,    # L1: 1:191
    "shoulder_lift": 345,   # L2: 1:345
    "elbow_flex": 191,      # L3: 1:191
    "wrist_flex": 147,      # L4: 1:147
    "wrist_roll": 147,      # L5: 1:147
    "gripper": 147,         # L6: 1:147
}

# Follower 减速比（所有关节都是 1:345）
FOLLOWER_GEAR_RATIO = 345

# 计算缩放比例：Follower_ratio / Leader_ratio
GEAR_RATIO_SCALES = {
    joint: FOLLOWER_GEAR_RATIO / ratio
    for joint, ratio in LEADER_GEAR_RATIOS.items()
}


def apply_gear_ratio_compensation(leader_action):
    """
    根据减速比缩放 Leader 动作，使其与 Follower 匹配
    
    Args:
        leader_action: Leader 的原始动作，格式 {"shoulder_pan.pos": value, ...}
    
    Returns:
        缩放后的动作，可以直接发送给 Follower
    """
    compensated_action = {}
    
    for key, value in leader_action.items():
        if key.endswith(".pos"):
            joint_name = key.replace(".pos", "")
            
            # 获取缩放比例
            scale = GEAR_RATIO_SCALES.get(joint_name, 1.0)
            
            # 应用缩放
            compensated_value = value * scale
            compensated_action[key] = compensated_value
        else:
            # 非位置值直接复制
            compensated_action[key] = value
    
    return compensated_action


def teleop_loop_with_gear_ratio(leader, follower, fps=30):
    """带减速比补偿的遥操作循环"""
    print("=" * 60)
    print("遥操作 - 带减速比补偿")
    print("=" * 60)
    print(f"\n频率: {fps} Hz")
    print("减速比补偿:")
    for joint, scale in GEAR_RATIO_SCALES.items():
        print(f"  {joint}: {scale:.3f}x")
    print("\n提示: 移动 Leader arm，Follower 会跟随")
    print("按 Ctrl+C 退出\n")
    
    loop_count = 0
    last_time = time.perf_counter()
    
    try:
        while True:
            loop_start = time.perf_counter()
            
            # 读取 Leader 动作
            try:
                raw_action = leader.get_action()
            except Exception as e:
                print(f"\n❌ Leader 读取失败: {e}")
                break
            
            # 应用减速比补偿
            compensated_action = apply_gear_ratio_compensation(raw_action)
            
            # 发送到 Follower
            try:
                follower.send_action(compensated_action)
            except Exception as e:
                print(f"\n❌ Follower 写入失败: {e}")
                break
            
            loop_count += 1
            
            # 计算实际频率（每 100 次循环计算一次）
            if loop_count % 100 == 0:
                current_time = time.perf_counter()
                elapsed = current_time - last_time
                actual_fps = 100 / elapsed if elapsed > 0 else 0
                last_time = current_time
                
                dt_s = time.perf_counter() - loop_start
                print(f"循环: {loop_count} | 实际频率: {actual_fps:.1f} Hz | 循环时间: {dt_s*1000:.1f}ms", end='\r')
            
            # 控制频率 - 使用更精确的方法
            dt_s = time.perf_counter() - loop_start
            sleep_time = (1.0 / fps) - dt_s
            if sleep_time > 0:
                time.sleep(sleep_time)
            
    except KeyboardInterrupt:
        print(f"\n\n停止遥操作 (总循环: {loop_count})")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()


def main():
    parser = argparse.ArgumentParser(description="带减速比补偿的遥操作")
    parser.add_argument("--follower-port", type=str, default="/dev/ttyACM0", help="Follower 端口")
    parser.add_argument("--leader-port", type=str, default="/dev/ttyACM1", help="Leader 端口")
    parser.add_argument("--follower-id", type=str, default="my_so101_follower", help="Follower 校准 ID")
    parser.add_argument("--leader-id", type=str, default="my_so101_leader", help="Leader 校准 ID")
    parser.add_argument("--fps", type=int, default=30, help="控制频率 (Hz)")
    
    args = parser.parse_args()
    
    # 创建配置
    follower_config = SO101FollowerConfig(port=args.follower_port, id=args.follower_id)
    leader_config = SO101LeaderConfig(port=args.leader_port, id=args.leader_id)
    
    # 创建设备
    follower = SO101Follower(follower_config)
    leader = SO101Leader(leader_config)
    
    try:
        # 连接设备
        print("连接设备...")
        leader.connect(calibrate=False)
        print("  ✓ Leader 已连接")
        
        time.sleep(0.5)  # 延迟，避免资源竞争
        
        follower.connect(calibrate=False)
        print("  ✓ Follower 已连接\n")
        
        time.sleep(0.5)  # 延迟，让设备稳定
        
        # 运行遥操作循环
        teleop_loop_with_gear_ratio(leader, follower, args.fps)
        
    except Exception as e:
        print(f"\n❌ 连接错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # 断开连接
        try:
            print("\n断开连接...")
            leader.disconnect()
            follower.disconnect()
            print("  ✓ 已断开")
        except:
            pass


if __name__ == "__main__":
    main()
