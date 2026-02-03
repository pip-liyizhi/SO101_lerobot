#!/usr/bin/env python3
"""
增强的 lerobot-record 包装脚本
添加 Enter 键支持和回合数显示（不修改源码）
"""

import sys
from pathlib import Path

# 加载键盘增强补丁（添加 Enter 键支持）
try:
    patch_path = Path(__file__).parent / "patch_record_enhanced.py"
    if patch_path.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("patch_record_enhanced", patch_path)
        patch_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patch_module)
        patch_module.apply_patches()
        print("✓ 已加载数据采集增强补丁（Enter 键支持 + 回合数显示）")
except Exception as e:
    print(f"⚠ 警告: 无法加载增强补丁: {e}")
    import traceback
    traceback.print_exc()

# 导入并运行 lerobot-record
from lerobot.scripts.lerobot_record import main

if __name__ == "__main__":
    sys.exit(main())
