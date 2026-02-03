#!/usr/bin/env python3
"""
检查所有 SO101 校准 ID
"""

import sys
from pathlib import Path

try:
    from lerobot.utils.constants import HF_LEROBOT_CALIBRATION, TELEOPERATORS, ROBOTS
except ImportError:
    print("❌ 无法导入 LeRobot 模块")
    print("请确保已激活虚拟环境: source venv/bin/activate")
    sys.exit(1)


def check_calibration_ids():
    """检查所有校准 ID"""
    print("=" * 60)
    print("SO101 校准 ID 检查")
    print("=" * 60)
    
    # Leader 校准
    leader_dir = HF_LEROBOT_CALIBRATION / TELEOPERATORS / "so101_leader"
    leader_files = list(leader_dir.glob("*.json")) if leader_dir.exists() else []
    
    print(f"\n📋 Leader 校准 (遥操作设备)")
    print(f"   目录: {leader_dir}")
    if leader_files:
        print(f"   找到 {len(leader_files)} 个校准文件:")
        for f in sorted(leader_files):
            size = f.stat().st_size / 1024  # KB
            print(f"     ✓ {f.stem} ({size:.1f} KB)")
    else:
        print("   ⚠️  未找到校准文件")
        print("   需要运行: lerobot-calibrate --teleop.type=so101_leader --teleop.id=YOUR_ID")
    
    # Follower 校准
    follower_dir = HF_LEROBOT_CALIBRATION / ROBOTS / "so101_follower"
    follower_files = list(follower_dir.glob("*.json")) if follower_dir.exists() else []
    
    print(f"\n📋 Follower 校准 (机器人)")
    print(f"   目录: {follower_dir}")
    if follower_files:
        print(f"   找到 {len(follower_files)} 个校准文件:")
        for f in sorted(follower_files):
            size = f.stat().st_size / 1024  # KB
            print(f"     ✓ {f.stem} ({size:.1f} KB)")
    else:
        print("   ⚠️  未找到校准文件")
        print("   需要运行: lerobot-calibrate --robot.type=so101_follower --robot.id=YOUR_ID")
    
    # 总结
    print("\n" + "=" * 60)
    print("📝 使用说明")
    print("=" * 60)
    
    if leader_files and follower_files:
        print("\n✅ 已找到校准文件，可以使用以下命令启动遥操作:")
        leader_id = leader_files[0].stem
        follower_id = follower_files[0].stem
        
        print(f"\nlerobot-teleoperate \\")
        print(f"    --robot.type=so101_follower \\")
        print(f"    --robot.port=/dev/ttyACM1 \\")
        print(f"    --robot.id={follower_id} \\")
        print(f"    --teleop.type=so101_leader \\")
        print(f"    --teleop.port=/dev/ttyACM0 \\")
        print(f"    --teleop.id={leader_id}")
    elif leader_files:
        print("\n⚠️  只有 Leader 校准，需要校准 Follower:")
        leader_id = leader_files[0].stem
        print(f"\nlerobot-calibrate \\")
        print(f"    --robot.type=so101_follower \\")
        print(f"    --robot.port=/dev/ttyACM1 \\")
        print(f"    --robot.id=my_so101_follower")
    elif follower_files:
        print("\n⚠️  只有 Follower 校准，需要校准 Leader:")
        follower_id = follower_files[0].stem
        print(f"\nlerobot-calibrate \\")
        print(f"    --teleop.type=so101_leader \\")
        print(f"    --teleop.port=/dev/ttyACM0 \\")
        print(f"    --teleop.id=my_so101_leader")
    else:
        print("\n⚠️  未找到任何校准文件，需要先校准:")
        print("\n# 校准 Follower")
        print("lerobot-calibrate \\")
        print("    --robot.type=so101_follower \\")
        print("    --robot.port=/dev/ttyACM1 \\")
        print("    --robot.id=my_so101_follower")
        print("\n# 校准 Leader")
        print("lerobot-calibrate \\")
        print("    --teleop.type=so101_leader \\")
        print("    --teleop.port=/dev/ttyACM0 \\")
        print("    --teleop.id=my_so101_leader")
    
    print("\n" + "=" * 60)
    print("💡 提示")
    print("=" * 60)
    print("  - 校准 ID 是唯一标识符，用于区分不同的设备")
    print("  - 所有命令必须使用与校准时相同的 ID")
    print("  - 校准文件保存在: ~/.cache/huggingface/lerobot/calibration/")


if __name__ == "__main__":
    check_calibration_ids()
