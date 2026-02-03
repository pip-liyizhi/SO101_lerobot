#!/usr/bin/env python3
"""
直接操作文件系统合并数据集，完全绕过网络请求
"""

import os
import sys
import shutil
import json
from pathlib import Path
import pandas as pd
from tqdm import tqdm

def merge_datasets_filesystem():
    """直接操作文件系统合并数据集"""
    print("=" * 60)
    print("合并数据集（文件系统操作）")
    print("=" * 60)
    
    root = Path(os.path.expanduser("~/.cache/huggingface/lerobot"))
    
    # 数据集列表
    dataset_names = [f"my_dataset_round_{i:03d}" for i in range(1, 10)]
    
    # 合并后的数据集名称
    merged_name = "hilserl_tomato_to_cup_9rounds"
    merged_path = root / "seeedstudio123" / merged_name
    
    print(f"源数据集数量: {len(dataset_names)}")
    print(f"合并后数据集: {merged_name}")
    print()
    
    # 检查数据集
    existing_paths = []
    total_frames = 0
    total_episodes = 0
    
    for name in dataset_names:
        dataset_path = root / "seeedstudio123" / name
        if dataset_path.exists():
            try:
                from lerobot.datasets.utils import load_info
                info = load_info(dataset_path)
                frames = info.get('total_frames', 0)
                episodes = info.get('total_episodes', 0)
                print(f"✓ {name}: {frames} 帧, {episodes} 回合")
                existing_paths.append((dataset_path, info))
                total_frames += frames
                total_episodes += episodes
            except Exception as e:
                print(f"✗ {name}: {e}")
        else:
            print(f"✗ {name}: 路径不存在")
    
    if len(existing_paths) == 0:
        print("\n✗ 没有找到可用的数据集")
        return False
    
    print(f"\n找到 {len(existing_paths)} 个数据集")
    print(f"总计: {total_frames} 帧, {total_episodes} 回合")
    print()
    
    # 检查合并后的数据集是否已存在
    if merged_path.exists():
        print(f"⚠️  合并后的数据集已存在: {merged_path}")
        try:
            from lerobot.datasets.utils import load_info
            info = load_info(merged_path)
            frames = info.get('total_frames', 0)
            episodes = info.get('total_episodes', 0)
            print(f"✓ 现有数据集: {frames} 帧, {episodes} 回合")
            if frames == total_frames and episodes == total_episodes:
                print("数据集已完整合并，无需重新合并")
                return True
            else:
                print("数据集不完整，将重新合并")
                shutil.rmtree(merged_path)
        except Exception as e:
            print(f"✗ 现有数据集无效，将重新合并: {e}")
            shutil.rmtree(merged_path)
    
    print("\n开始合并数据集...")
    
    # 创建输出目录
    merged_path.mkdir(parents=True, exist_ok=True)
    (merged_path / "meta").mkdir(exist_ok=True)
    (merged_path / "data").mkdir(exist_ok=True)
    (merged_path / "videos").mkdir(exist_ok=True)
    
    # 合并 info.json
    first_info = existing_paths[0][1]
    merged_info = first_info.copy()
    merged_info['total_frames'] = total_frames
    merged_info['total_episodes'] = total_episodes
    
    with open(merged_path / "meta" / "info.json", 'w') as f:
        json.dump(merged_info, f, indent=2)
    
    print("✓ 创建合并数据集元数据")
    
    # 使用 lerobot 的合并工具（如果可用）
    try:
        # 尝试使用 aggregate_datasets，但需要先创建元数据对象
        from lerobot.datasets.aggregate import aggregate_datasets
        
        repo_ids = [f"seeedstudio123/{p.name}" for p, _ in existing_paths]
        roots_list = [root / "seeedstudio123"] * len(existing_paths)
        
        print(f"\n使用 aggregate_datasets 合并...")
        print(f"这可能需要一些时间...")
        
        # 临时禁用离线模式以加载本地数据集
        old_offline = os.environ.get('HF_HUB_OFFLINE', '0')
        # 不设置离线模式，让它在本地查找
        
        aggregate_datasets(
            repo_ids=repo_ids,
            aggr_repo_id=f"seeedstudio123/{merged_name}",
            roots=roots_list,
            aggr_root=merged_path,
        )
        
        os.environ['HF_HUB_OFFLINE'] = old_offline
        
        print("✓ 数据集合并成功")
        print(f"✓ 保存位置: {merged_path}")
        
        # 验证
        from lerobot.datasets.utils import load_info
        info = load_info(merged_path)
        frames = info.get('total_frames', 0)
        episodes = info.get('total_episodes', 0)
        print(f"✓ 合并后数据集: {frames} 帧, {episodes} 回合")
        
        return True
        
    except Exception as e:
        print(f"✗ 使用 aggregate_datasets 失败: {e}")
        print("\n尝试手动合并...")
        import traceback
        traceback.print_exc()
        
        # 手动合并逻辑（简化版）
        print("手动合并功能需要更多实现，建议:")
        print("1. 等待网络恢复后使用标准工具合并")
        print("2. 或使用单个数据集先开始训练")
        return False

if __name__ == "__main__":
    success = merge_datasets_filesystem()
    sys.exit(0 if success else 1)
