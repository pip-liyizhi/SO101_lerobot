#!/usr/bin/env python3
"""
添加动作调试信息（不修改源码）
用于诊断机械臂抖动和无动作问题
"""

import sys
import logging
from pathlib import Path

workspace_path = Path(__file__).parent.parent
sys.path.insert(0, str(workspace_path))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def patch_robot_send_action():
    """为 robot.send_action 打补丁，添加调试信息"""
    try:
        from lerobot.robots.so101_follower.so101_follower import SO101Follower
        import numpy as np
        
        # 保存原始方法
        original_send_action = SO101Follower.send_action
        
        def send_action_patched(self, action):
            """记录动作统计，并在归一化输出时做温和的增量控制"""
            # 提取动作值
            action_values = []
            action_keys = []
            for key, val in action.items():
                if key.endswith(".pos"):
                    action_values.append(float(val))
                    action_keys.append(key)
            
            if action_values:
                action_array = np.array(action_values)
                action_norm = np.linalg.norm(action_array)
                action_max = np.max(np.abs(action_array))
                
                # 每 50 步打印一次（避免刷屏）
                if not hasattr(self, '_action_step_count'):
                    self._action_step_count = 0
                self._action_step_count += 1
                
                if self._action_step_count % 50 == 0:
                    logger.info(f"[DEBUG action] 原始动作范数: {action_norm:.4f}, 最大绝对值: {action_max:.4f}")
                    logger.info(f"[DEBUG action] 原始动作值: {action_array[:6]}")  # 只打印前6个关节
                
                # 如果动作幅值很小，说明仍处于归一化范围
                # 采用“增量控制”，避免直接回到原点
                if action_max <= 2.0:
                    DELTA_SCALE = 2.0
                    DELTA_CLIP = 2.0
                    delta = np.clip(action_array * DELTA_SCALE, -DELTA_CLIP, DELTA_CLIP)
                    try:
                        present_pos = self.bus.sync_read("Present_Position")
                        current = np.array([present_pos[key.removesuffix(".pos")] for key in action_keys], dtype=float)
                        new_action = current + delta
                        for i, key in enumerate(action_keys):
                            if key.startswith("gripper"):
                                action[key] = float(np.clip(new_action[i], 0.0, 100.0))
                            else:
                                action[key] = float(np.clip(new_action[i], -100.0, 100.0))
                    except Exception:
                        # 如果读取失败，退回到温和的绝对缩放
                        scaled = np.clip(action_array * 30.0, -30.0, 30.0)
                        for i, key in enumerate(action_keys):
                            if key.startswith("gripper"):
                                action[key] = float(np.clip(scaled[i], 0.0, 100.0))
                            else:
                                action[key] = float(scaled[i])
                    
                    if not hasattr(self, "_action_scale_logged"):
                        logger.info("[FIX action] 归一化输出已转换为小步增量控制")
                        self._action_scale_logged = True

            # 限制单步相对变化，避免通信错误或抖动
            if getattr(self.config, "max_relative_target", None) is None:
                self.config.max_relative_target = 5.0
            return original_send_action(self, action)
        
        # 替换方法
        SO101Follower.send_action = send_action_patched
        
        logger.info("✓ 已为 send_action 打补丁（添加动作调试信息）")
        return True
        
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def apply_patches():
    """应用所有补丁"""
    return patch_robot_send_action()


# 自动应用补丁（如果作为模块导入）
if __name__ != "__main__":
    try:
        apply_patches()
    except Exception:
        pass


if __name__ == "__main__":
    success = apply_patches()
    if success:
        print("✓ 动作调试补丁已应用")
        print("  使用方法：在运行 lerobot-record 前导入此模块")
        print("  import my_scripts.patch_action_debug")
    else:
        print("✗ 补丁应用失败")
        sys.exit(1)
