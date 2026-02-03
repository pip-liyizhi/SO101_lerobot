#!/usr/bin/env python3
"""
简化的遥操作脚本，跳过 Follower 观察读取
解决通信冲突问题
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


def simple_teleop_loop(leader, follower, fps=30, shoulder_lift_scale=0.5):
    """简化的遥操作循环，不读取 Follower 观察"""
    print("=" * 60)
    print("简化遥操作 - 跳过 Follower 观察读取")
    print("=" * 60)
    print(f"\n频率: {fps} Hz")
    print(f"关节2 (shoulder_lift): 缩放 {shoulder_lift_scale}x, 偏移 -90.0")
    print(f"关节3 (elbow_flex): 缩放 0.5x")
    print("提示: 移动 Leader arm，Follower 会跟随")
    print("按 Ctrl+C 退出\n")
    
    loop_count = 0
    
    try:
        while True:
            loop_start = time.perf_counter()
            
            # 只读取 Leader 动作（不读取 Follower 观察）
            try:
                raw_action = leader.get_action()
            except Exception as e:
                print(f"\n❌ Leader 读取失败: {e}")
                break
            
            # 对第二个和第三个关节做补偿
            # 其他关节保持原样（因为末端三个关节映射很好）
            compensated_action = raw_action.copy()
            
            # 关节2 (shoulder_lift): 缩放 + 偏移
            # 根据用户反馈：主臂0度->从臂90度，主臂45度->从臂135度，主臂90度->从臂180度
            # 这说明：从臂 = 主臂 + 90度（在缩放后）
            # 如果缩放已经正确，那么需要减去90度偏移来补偿
            if "shoulder_lift.pos" in compensated_action:
                original_value = raw_action["shoulder_lift.pos"]
                # 先缩放，再减去偏移（从臂总是比主臂多90度，所以减去90）
                compensated_action["shoulder_lift.pos"] = original_value * shoulder_lift_scale - 90.0
            
            # 关节3 (elbow_flex): 主臂动1倍，从臂动2倍，需要0.5缩放
            if "elbow_flex.pos" in compensated_action:
                compensated_action["elbow_flex.pos"] = raw_action["elbow_flex.pos"] * 0.5
            
            # 发送到 Follower
            try:
                follower.send_action(compensated_action)
            except Exception as e:
                print(f"\n❌ Follower 写入失败: {e}")
                break
            
            loop_count += 1
            dt_s = time.perf_counter() - loop_start
            loop_hz = 1 / dt_s if dt_s > 0 else 0
            
            # 每 10 次循环显示一次
            if loop_count % 10 == 0:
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
    parser = argparse.ArgumentParser(description="简化遥操作（跳过 Follower 观察）")
    parser.add_argument("--follower-port", type=str, default="/dev/ttyACM0", help="Follower 端口")
    parser.add_argument("--leader-port", type=str, default="/dev/ttyACM1", help="Leader 端口")
    parser.add_argument("--follower-id", type=str, default="my_so101_follower", help="Follower 校准 ID")
    parser.add_argument("--leader-id", type=str, default="my_so101_leader", help="Leader 校准 ID")
    parser.add_argument("--fps", type=int, default=30, help="控制频率 (Hz)")
    parser.add_argument("--shoulder-lift-scale", type=float, default=0.5, 
                       help="第二个关节缩放比例 (默认 0.5，如果主臂移动一半从臂移动一圈)")
    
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
        simple_teleop_loop(leader, follower, args.fps, args.shoulder_lift_scale)
        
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
