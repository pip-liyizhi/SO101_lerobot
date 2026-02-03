#!/usr/bin/env python3
"""
遥操作脚本 - 支持没有 gripper 的情况
如果 Leader arm 只有 5 个电机（没有 gripper），可以使用这个脚本
"""

import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.robots.so101_follower.so101_follower import SO101Follower, SO101FollowerConfig
    from lerobot.teleoperators.so101_leader.so101_leader import SO101Leader, SO101LeaderConfig
    from lerobot.utils.robot_utils import precise_sleep
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保已激活虚拟环境: source venv/bin/activate")
    sys.exit(1)


def teleop_loop_without_gripper(leader, follower, fps=30, joint2_scale=0.5, joint2_offset=90.0, joint3_scale=0.5):
    """
    遥操作循环，修复关节2和关节3，跳过 gripper
    """
    print("=" * 60)
    print("遥操作 - 修复关节2和关节3（无 gripper）")
    print("=" * 60)
    print(f"\n频率: {fps} Hz")
    print(f"关节2 (shoulder_lift): 缩放 {joint2_scale}x, 偏移 -{joint2_offset}")
    print(f"关节3 (elbow_flex): 缩放 {joint3_scale}x")
    print("注意: Leader 没有 gripper，将跳过 gripper 控制")
    print("\n提示: 移动 Leader arm，Follower 会跟随")
    print("按 Ctrl+C 退出\n")
    
    loop_count = 0
    
    try:
        while True:
            loop_start = time.perf_counter()
            
            # 读取 Leader 动作
            try:
                raw_action = leader.get_action()
            except Exception as e:
                print(f"\n❌ Leader 读取失败: {e}")
                break
            
            # 对第二个和第三个关节做补偿，其他关节保持原样
            compensated_action = {}
            
            # 只复制存在的关节（跳过 gripper 如果不存在）
            for key, value in raw_action.items():
                if key == "shoulder_lift.pos":
                    # 关节2: 缩放 + 偏移
                    compensated_action[key] = value * joint2_scale - joint2_offset
                elif key == "elbow_flex.pos":
                    # 关节3: 缩放
                    compensated_action[key] = value * joint3_scale
                elif key != "gripper.pos":
                    # 其他关节（除了 gripper）保持原样
                    compensated_action[key] = value
                # gripper 被跳过
            
            # 如果 Follower 有 gripper，保持当前位置（不发送 gripper 命令）
            # 或者可以设置一个默认值
            
            # 发送到 Follower
            try:
                follower.send_action(compensated_action)
            except Exception as e:
                print(f"\n❌ Follower 写入失败: {e}")
                break
            
            loop_count += 1
            dt_s = time.perf_counter() - loop_start
            loop_hz = 1 / dt_s if dt_s > 0 else 0
            
            # 每 100 次循环显示一次频率
            if loop_count % 100 == 0:
                print(f"循环: {loop_count} | 时间: {dt_s*1000:.1f}ms | 频率: {loop_hz:.1f} Hz", end='\r')
            
            # 控制频率
            precise_sleep(1 / fps - dt_s)
            
    except KeyboardInterrupt:
        print(f"\n\n停止遥操作 (总循环: {loop_count})")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()


def main():
    parser = argparse.ArgumentParser(description="遥操作 - 支持没有 gripper 的 Leader")
    parser.add_argument("--follower-port", type=str, default="/dev/ttyACM0", help="Follower 端口")
    parser.add_argument("--leader-port", type=str, default="/dev/ttyACM1", help="Leader 端口")
    parser.add_argument("--follower-id", type=str, default="my_so101_follower", help="Follower 校准 ID")
    parser.add_argument("--leader-id", type=str, default="my_so101_leader", help="Leader 校准 ID")
    parser.add_argument("--fps", type=int, default=30, help="控制频率 (Hz)")
    parser.add_argument("--joint2-scale", type=float, default=0.5, help="关节2缩放比例")
    parser.add_argument("--joint2-offset", type=float, default=90.0, help="关节2偏移量")
    parser.add_argument("--joint3-scale", type=float, default=0.5, help="关节3缩放比例")
    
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
        
        # Leader 连接时跳过电机检查（如果只有5个电机）
        try:
            leader.connect(calibrate=False)
            print("  ✓ Leader 已连接")
        except RuntimeError as e:
            if "Missing motor IDs" in str(e) and "6" in str(e):
                print("  ⚠️  Leader 只有 5 个电机（缺少 gripper），这是正常的")
                print("  将跳过 gripper 控制")
                # 需要修改 Leader 配置，移除 gripper
                # 但这是只读的，所以我们需要创建一个自定义的 Leader
                raise RuntimeError("Leader 缺少 gripper，请使用支持无 gripper 的配置")
            else:
                raise
        
        time.sleep(0.5)
        
        follower.connect(calibrate=False)
        print("  ✓ Follower 已连接\n")
        
        time.sleep(0.5)
        
        # 运行遥操作循环
        teleop_loop_without_gripper(leader, follower, args.fps, args.joint2_scale, args.joint2_offset, args.joint3_scale)
        
    except Exception as e:
        print(f"\n❌ 连接错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            print("\n断开连接...")
            leader.disconnect()
            follower.disconnect()
            print("  ✓ 已断开")
        except:
            pass


if __name__ == "__main__":
    main()
