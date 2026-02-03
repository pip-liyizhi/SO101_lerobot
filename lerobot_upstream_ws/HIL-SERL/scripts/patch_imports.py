#!/usr/bin/env python3
"""
补丁：确保所有必要的模块在配置解析前被导入
"""

import sys

def patch_imports():
    """在配置解析前导入所有必要的模块"""
    # 导入机器人模块
    try:
        from lerobot.robots import so101_follower, so100_follower
        print("✓ 机器人模块已导入")
    except Exception as e:
        print(f"⚠️  机器人模块导入失败: {e}")
    
    # 导入遥操作模块
    try:
        from lerobot.teleoperators import so101_leader, gamepad, keyboard
        print("✓ 遥操作模块已导入")
    except Exception as e:
        print(f"⚠️  遥操作模块导入失败: {e}")
    
    # 导入摄像头模块
    try:
        from lerobot.cameras import opencv
        print("✓ 摄像头模块已导入")
    except Exception as e:
        print(f"⚠️  摄像头模块导入失败: {e}")

if __name__ == "__main__":
    patch_imports()
