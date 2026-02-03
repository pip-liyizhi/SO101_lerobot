#!/usr/bin/env python3
"""
增强的 lerobot-train 包装脚本
增加时间戳容差，容忍视频时间戳同步误差
"""

import sys
from pathlib import Path

# 加载时间戳容差补丁
try:
    patch_path = Path(__file__).parent / "patch_tolerance.py"
    if patch_path.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("patch_tolerance", patch_path)
        patch_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patch_module)
        patch_module.apply_patches()
        print("✓ 已加载时间戳容差补丁（容忍视频时间戳同步误差）")
except Exception as e:
    print(f"⚠ 警告: 无法加载容差补丁: {e}")
    import traceback
    traceback.print_exc()

# 加载 Diffusion 多相机分辨率统一补丁（合并数据集多 round 分辨率不一致时使用）
try:
    patch_resize_path = Path(__file__).parent / "patch_diffusion_resize.py"
    if patch_resize_path.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("patch_diffusion_resize", patch_resize_path)
        patch_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patch_module)
        patch_module.apply_patches()
except Exception as e:
    pass  # 非 diffusion 时忽略

# 导入并运行 lerobot-train
from lerobot.scripts.lerobot_train import main

if __name__ == "__main__":
    sys.exit(main())
