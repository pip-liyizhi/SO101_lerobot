#!/usr/bin/env python3
"""
检查 Leader arm 当前位置，判断是否适合校准
"""

import sys
from pathlib import Path

# 添加 lerobot 到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from lerobot.teleoperators.so101_leader.so101_leader import SO101Leader
    from lerobot.teleoperators.so101_leader.config_so101_leader import SO101LeaderConfig
except ImportError as e:
    print(f"❌ 导入错误: {e}")
    print("请确保已激活虚拟环境: source venv/bin/activate")
    sys.exit(1)


def check_positions(port: str, leader_id: str = "check_position"):
    """检查当前位置并给出建议"""
    print("=" * 60)
    print("检查 Leader arm 当前位置")
    print("=" * 60)
    print(f"\n端口: {port}")
    print(f"ID: {leader_id}\n")
    
    try:
        # 创建配置
        config = SO101LeaderConfig(port=port, id=leader_id)
        
        # 连接 Leader
        leader = SO101Leader(config)
        leader.connect(calibrate=False)  # 不自动校准
        print("✓ Leader arm 已连接\n")
        
        # 禁用扭矩以便手动移动
        leader.bus.disable_torque()
        print("✓ 扭矩已禁用，可以手动移动关节\n")
        
        # 读取当前位置
        positions = leader.bus.sync_read("Present_Position", normalize=False)
        
        print("\n" + "=" * 60)
        print("当前位置分析")
        print("=" * 60)
        print(f"{'关节':<15} | {'当前位置':>8} | {'计算Offset':>10} | {'最大Offset':>10} | {'状态':>10}")
        print("-" * 60)
        
        max_res = 4095  # 12-bit 编码器
        half_turn = int(max_res / 2)  # 2047
        max_offset = 2047  # sign-magnitude 编码的最大值
        
        issues = []
        for motor, pos in positions.items():
            # 计算期望的 offset
            desired_offset = pos - half_turn
            abs_offset = abs(desired_offset)
            
            # 判断状态
            if abs_offset <= max_offset:
                status = "✓ 正常"
            else:
                status = "✗ 超出范围"
                issues.append((motor, pos, desired_offset))
            
            print(f"{motor:<15} | {pos:>8} | {desired_offset:>10} | {max_offset:>10} | {status:>10}")
        
        print("\n" + "=" * 60)
        
        if issues:
            print("⚠️  发现问题：以下关节需要调整位置\n")
            for motor, pos, offset in issues:
                print(f"  关节: {motor}")
                print(f"    当前位置: {pos}")
                print(f"    计算出的 offset: {offset}")
                print(f"    最大允许 offset: ±{max_offset}")
                print(f"    超出: {abs(offset) - max_offset}")
                
                # 计算建议位置
                if offset > 0:
                    # offset 为正，需要减小位置
                    suggested_pos = half_turn + max_offset - 100  # 留一些余量
                    print(f"    建议移动到: ~{suggested_pos} (减小 {pos - suggested_pos})")
                else:
                    # offset 为负，需要增大位置
                    suggested_pos = half_turn - max_offset + 100  # 留一些余量
                    print(f"    建议移动到: ~{suggested_pos} (增大 {suggested_pos - pos})")
                print()
            
            print("\n" + "=" * 60)
            print("修复建议")
            print("=" * 60)
            print("\n1. 手动移动 Leader arm 到中间位置：")
            print("   - 每个关节应该大约在运动范围的中间")
            print("   - 目标位置应该是 ~2047（半圈）")
            print("\n2. 重新运行此脚本检查位置：")
            print(f"   python scripts/check_calibration_position.py --port {port}")
            print("\n3. 当所有关节显示 '✓ 正常' 后，再运行校准：")
            print(f"   lerobot-calibrate --teleop.type=so101_leader --teleop.port={port} --teleop.id={leader_id}")
        else:
            print("✓ 所有关节位置正常，可以开始校准！\n")
            print("运行校准命令：")
            print(f"   lerobot-calibrate --teleop.type=so101_leader --teleop.port={port} --teleop.id={leader_id}")
        
        leader.disconnect()
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="检查 Leader arm 当前位置")
    parser.add_argument("--port", type=str, default="/dev/ttyACM1", help="Leader arm 端口")
    parser.add_argument("--id", type=str, default="check_position", help="临时 ID")
    
    args = parser.parse_args()
    
    check_positions(args.port, args.id)
