#!/usr/bin/env python3
"""
为 lerobot-record 添加 Enter 键支持和回合数显示（不修改源码）
通过猴子补丁扩展键盘监听器功能
"""

import logging
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def patch_keyboard_listener():
    """扩展键盘监听器，添加 Enter 键支持"""
    try:
        from lerobot.utils.control_utils import init_keyboard_listener as original_init_keyboard_listener
        from pynput import keyboard
        
        def enhanced_init_keyboard_listener():
            """增强的键盘监听器，支持 Enter 键"""
            # 调用原始函数获取基础功能
            listener, events = original_init_keyboard_listener()
            
            # 如果已经在 headless 模式，直接返回
            if listener is None:
                return listener, events
            
            # 获取原始的 on_press 函数
            original_on_press = listener._on_press if hasattr(listener, '_on_press') else None
            
            def enhanced_on_press(key):
                """增强的按键处理，添加 Enter 键支持"""
                try:
                    # 处理 Enter 键（等同于右箭头键）
                    if key == keyboard.Key.enter:
                        print("\n[Enter 键] 提前结束当前回合，进入下一个回合...")
                        events["exit_early"] = True
                    # 保留原有的按键处理
                    elif key == keyboard.Key.right:
                        print("\n[右箭头] 提前结束当前回合，进入下一个回合...")
                        events["exit_early"] = True
                    elif key == keyboard.Key.left:
                        print("\n[左箭头] 取消当前回合，重新录制...")
                        events["rerecord_episode"] = True
                        events["exit_early"] = True
                    elif key == keyboard.Key.esc:
                        print("\n[ESC] 停止数据采集...")
                        events["stop_recording"] = True
                        events["exit_early"] = True
                except Exception as e:
                    logger.error(f"处理按键时出错: {e}")
            
            # 替换监听器的 on_press 函数
            listener._on_press = enhanced_on_press
            
            return listener, events
        
        # 替换原始函数
        import lerobot.utils.control_utils as control_utils
        control_utils.init_keyboard_listener = enhanced_init_keyboard_listener
        
        logger.info("✓ 已为键盘监听器添加 Enter 键支持（不修改源码）")
        return True
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def apply_patches():
    """应用所有补丁"""
    return patch_keyboard_listener()


if __name__ != "__main__":
    try:
        apply_patches()
    except Exception:
        pass

if __name__ == "__main__":
    success = apply_patches()
    if success:
        print("✓ 键盘监听器补丁已应用")
    else:
        sys.exit(1)
