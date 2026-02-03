#!/usr/bin/env python3
"""
修复 rerun viewer 显示问题（不修改源码）
添加调试信息，确保图像正确传递给 rerun
"""

import sys
import logging
from pathlib import Path

workspace_path = Path(__file__).parent.parent
sys.path.insert(0, str(workspace_path))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def patch_log_rerun_data():
    """为 log_rerun_data 打补丁，添加调试信息"""
    try:
        from lerobot.utils.visualization_utils import log_rerun_data
        import numpy as np
        import rerun as rr
        try:
            import torch
        except Exception:
            torch = None
        
        # 保存原始函数
        original_log_rerun_data = log_rerun_data
        
        def _to_numpy_image(value):
            """将 torch/numpy 图像统一转换为 numpy，保证可被 rerun 记录。"""
            if value is None:
                return None
            if torch is not None and isinstance(value, torch.Tensor):
                value = value.detach().cpu().numpy()
            if isinstance(value, np.ndarray):
                # 如果是 float 且范围在 [0, 1]，转换为 uint8
                if np.issubdtype(value.dtype, np.floating):
                    vmax = np.nanmax(value)
                    vmin = np.nanmin(value)
                    if 0.0 <= vmin and vmax <= 1.0:
                        value = (value * 255.0).clip(0, 255).astype(np.uint8)
                return value
            return value

        def log_rerun_data_patched(observation=None, action=None):
            """修复后的 log_rerun_data，确保图像键与类型正确"""
            if observation:
                fixed_observation = {}
                for k, v in observation.items():
                    if v is None:
                        continue

                    # 支持 observation 中嵌套 images 字典的情况
                    if k == "images" and isinstance(v, dict):
                        for img_k, img_v in v.items():
                            fixed_observation[f"images.{img_k}"] = _to_numpy_image(img_v)
                        continue

                    # 处理常见摄像头键
                    if k in ["base_0_rgb", "left_wrist_0_rgb", "right_wrist_0_rgb"]:
                        fixed_observation[f"images.{k}"] = _to_numpy_image(v)
                    else:
                        fixed_observation[k] = _to_numpy_image(v)

                observation = fixed_observation
                if not hasattr(log_rerun_data_patched, "_logged_keys"):
                    img_keys = [k for k, v in observation.items() if isinstance(v, np.ndarray) and v.ndim == 3]
                    logger.info(f"[rerun] 图像键: {img_keys[:6]}")
                    log_rerun_data_patched._logged_keys = True
            
            # 调用原始函数
            return original_log_rerun_data(observation=observation, action=action)
        
        # 替换函数
        import lerobot.utils.visualization_utils as vis_utils
        vis_utils.log_rerun_data = log_rerun_data_patched
        
        logger.info("✓ 已为 log_rerun_data 打补丁（确保图像显示）")
        return True
        
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def apply_patches():
    """应用所有补丁"""
    return patch_log_rerun_data()


# 自动应用补丁（如果作为模块导入）
if __name__ != "__main__":
    try:
        apply_patches()
    except Exception:
        pass


if __name__ == "__main__":
    success = apply_patches()
    if success:
        print("✓ rerun 显示调试补丁已应用")
        print("  使用方法：在运行 lerobot-record 前导入此模块")
        print("  import my_scripts.patch_rerun_display")
    else:
        print("✗ 补丁应用失败")
        sys.exit(1)
