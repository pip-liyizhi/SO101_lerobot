#!/usr/bin/env python3
"""
检查动作值单位匹配问题
诊断 Pi0.5 输出和 SO101 期望的动作值单位
"""

import sys
import torch
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

def check_action_units():
    """检查动作值单位"""
    print("=" * 70)
    print("动作值单位诊断")
    print("=" * 70)
    
    # 1. 检查 SO101 期望的动作值单位
    print("\n[1] SO101Follower 期望的动作值单位：")
    try:
        from lerobot.robots.so101_follower.so101_follower import SO101Follower
        from lerobot.robots.so101_follower.config_so101_follower import SO101FollowerConfig
        
        # 创建配置（使用默认值）
        config = SO101FollowerConfig(port="/dev/ttyACM0", id="test")
        print(f"  - use_degrees: {config.use_degrees}")
        print(f"  - 如果 use_degrees=False: 使用 RANGE_M100_100，期望值在 [-100, 100] 范围内")
        print(f"  - 如果 use_degrees=True: 使用 DEGREES，期望值是角度（度）")
        print(f"  - gripper: 使用 RANGE_0_100，期望值在 [0, 100] 范围内")
        
        # 检查 _unnormalize 的转换
        print(f"\n  - send_action 接收的动作值会被 _unnormalize 转换：")
        print(f"    * RANGE_M100_100: 输入 [-100, 100] → 转换为电机原始位置值")
        print(f"    * DEGREES: 输入角度值 → 转换为电机原始位置值")
        
    except Exception as e:
        print(f"  ✗ 无法加载 SO101Follower: {e}")
    
    # 2. 检查 Pi0.5 输出的动作值单位
    print("\n[2] Pi0.5 输出的动作值单位：")
    try:
        from lerobot.policies.pi05 import PI05Policy
        
        policy_path = Path(__file__).parent.parent / "models" / "pi05_base"
        if not policy_path.exists():
            print(f"  ⚠ 模型路径不存在: {policy_path}")
        else:
            print(f"  - 模型路径: {policy_path}")
            print(f"  - 使用 QUANTILES 归一化")
            print(f"  - postprocessor 包含 unnormalizer_processor")
            print(f"  - 反归一化公式: (tensor + 1.0) * denom / 2.0 + q01")
            print(f"  - 反归一化后的值在 [q01, q99] 范围内")
            print(f"  - 需要检查训练数据集的 q01 和 q99 统计信息")
            
            # 尝试加载数据集统计信息
            stats_path = policy_path / "stats.json"
            if stats_path.exists():
                import json
                with open(stats_path, 'r') as f:
                    stats = json.load(f)
                if "action" in stats and "q01" in stats["action"] and "q99" in stats["action"]:
                    q01 = stats["action"]["q01"]
                    q99 = stats["action"]["q99"]
                    print(f"\n  ✓ 找到动作统计信息：")
                    print(f"    - q01 (1%分位数): {q01}")
                    print(f"    - q99 (99%分位数): {q99}")
                    print(f"    - 反归一化后的动作值范围: [{q01}, {q99}]")
                    
                    # 检查是否匹配 SO101 的期望范围
                    if config.use_degrees:
                        print(f"\n  ⚠ 警告: SO101 使用 DEGREES，但 Pi0.5 输出范围是 [{q01}, {q99}]")
                        print(f"    如果 q01 和 q99 不在角度范围内，需要转换")
                    else:
                        print(f"\n  ⚠ 警告: SO101 使用 RANGE_M100_100 (期望 [-100, 100])")
                        print(f"    但 Pi0.5 输出范围是 [{q01}, {q99}]")
                        if abs(q01) > 100 or abs(q99) > 100:
                            print(f"    ✗ 单位不匹配！需要缩放转换")
                        else:
                            print(f"    ✓ 范围匹配，但需要确认单位是否正确")
                else:
                    print(f"  ⚠ 未找到动作统计信息 (q01, q99)")
            else:
                print(f"  ⚠ 未找到 stats.json 文件")
                
    except Exception as e:
        print(f"  ✗ 无法检查 Pi0.5: {e}")
        import traceback
        traceback.print_exc()
    
    # 3. 检查实际输出的动作值
    print("\n[3] 实际输出的动作值分析：")
    print("  从日志看，动作值在 0.5-1.2 范围内")
    print("  这可能意味着：")
    print("  a) 动作值是相对动作（delta），需要累积到当前位置")
    print("  b) 动作值单位不匹配（例如：弧度 vs 归一化值）")
    print("  c) 动作值需要进一步转换")
    
    # 4. 建议
    print("\n[4] 建议的解决方案：")
    print("  1. 检查 Pi0.5 训练数据集使用的动作空间单位")
    print("  2. 如果训练数据使用 RANGE_M100_100，那么反归一化后应该在 [-100, 100]")
    print("  3. 如果训练数据使用其他单位（如弧度），需要转换")
    print("  4. 如果动作值是相对动作（delta），需要累积：goal = current + delta")
    print("  5. 当前的动作缩放（0.1）可能是临时方案，需要找到正确的单位转换")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    check_action_units()
