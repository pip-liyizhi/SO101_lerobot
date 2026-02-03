#!/usr/bin/env python3
"""
显示 Leader arm 六个关节的实时位置值
"""

import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.teleoperators.so101_leader.so101_leader import SO101Leader
    from lerobot.teleoperators.so101_leader.config_so101_leader import SO101LeaderConfig
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="显示 Leader arm 六个关节的实时位置值")
    parser.add_argument("--port", type=str, default="/dev/ttyACM1", help="Leader arm 端口")
    parser.add_argument("--id", type=str, default="my_so101_leader", help="Leader 校准 ID")
    parser.add_argument("--interval", type=float, default=0.1, help="更新间隔（秒）")
    
    args = parser.parse_args()
    
    # 创建配置
    config = SO101LeaderConfig(port=args.port, id=args.id)
    
    # 创建 Leader
    leader = SO101Leader(config)
    
    try:
        # 连接设备
        leader.connect(calibrate=False)
        
        # 关节顺序
        joint_order = [
            "shoulder_pan.pos",
            "shoulder_lift.pos",
            "elbow_flex.pos",
            "wrist_flex.pos",
            "wrist_roll.pos",
            "gripper.pos",
        ]
        
        print("实时位置值（按 Ctrl+C 退出）\n")
        
        try:
            while True:
                # 读取当前位置
                action = leader.get_action()
                
                # 显示六个关节的值
                values = [f"{action.get(key, 0):.4f}" for key in joint_order]
                print(f"{' '.join(values)}", flush=True)
                
                time.sleep(args.interval)
                
        except KeyboardInterrupt:
            print("\n已停止")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            leader.disconnect()
        except:
            pass


if __name__ == "__main__":
    main()
