#!/usr/bin/env python3
"""
补丁：处理离线模式下的视觉编码器下载问题
"""

import os
import sys

def patch_offline_vision():
    """设置离线模式环境变量"""
    # 设置 HuggingFace Hub 离线模式
    os.environ['HF_HUB_OFFLINE'] = '1'
    
    # 尝试从本地缓存加载模型
    # 如果模型不存在，可能需要先下载或使用其他模型
    
    print("✓ 已设置离线模式")
    print("⚠️  注意: helper2424/resnet10 需要本地缓存")
    print("   如果模型不存在，请先在有网络的环境下载")

if __name__ == "__main__":
    patch_offline_vision()
