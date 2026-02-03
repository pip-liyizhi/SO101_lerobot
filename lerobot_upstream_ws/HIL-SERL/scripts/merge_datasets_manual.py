#!/usr/bin/env python3
"""
手动合并数据集，绕过网络请求
"""

import os
import sys
import shutil
from pathlib import Path

# 设置离线模式
os.environ['HF_HUB_OFFLINE'] = '1'

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_datasets_manual():
    """手动合并数据集"""
    print("=" * 60)
    print("合并数据集（手动方式，绕过网络）")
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
                existing_paths.append(dataset_path)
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
            return True
        except Exception as e:
            print(f"✗ 现有数据集无效，将重新合并: {e}")
            shutil.rmtree(merged_path)
    
    # 使用 aggregate_datasets，但先加载元数据
    try:
        from lerobot.datasets.aggregate import aggregate_datasets
        from lerobot.datasets.lerobot_dataset import LeRobotDatasetMetadata
        from lerobot.datasets.utils import load_info
        
        print("加载数据集元数据...")
        # 直接使用本地路径创建元数据，避免网络请求
        metadatas = []
        for dataset_path in existing_paths:
            print(f"  加载 {dataset_path.name} 元数据...")
            # 使用本地路径直接加载元数据
            try:
                # 创建元数据对象，指定本地路径
                metadata = LeRobotDatasetMetadata(
                    repo_id=f"seeedstudio123/{dataset_path.name}",
                    root=dataset_path,
                )
                metadatas.append(metadata)
            except Exception as e:
                print(f"    ⚠️  警告: {e}")
                # 如果失败，尝试使用默认方式
                import traceback
                traceback.print_exc()
                return False
        
        print(f"\n合并 {len(metadatas)} 个数据集...")
        
        # 使用 aggregate_datasets
        # 需要传入 repo_ids 和 roots
        repo_ids = [f"seeedstudio123/{p.name}" for p in existing_paths]
        roots = [root / "seeedstudio123"] * len(existing_paths)
        
        aggregate_datasets(
            repo_ids=repo_ids,
            aggr_repo_id=f"seeedstudio123/{merged_name}",
            roots=roots,
            aggr_root=merged_path,
        )
        
        print("✓ 数据集合并成功")
        print(f"✓ 保存位置: {merged_path}")
        
        # 验证合并后的数据集
        try:
            info = load_info(merged_path)
            frames = info.get('total_frames', 0)
            episodes = info.get('total_episodes', 0)
            print(f"✓ 合并后数据集: {frames} 帧, {episodes} 回合")
        except Exception as e:
            print(f"⚠️  无法验证数据集: {e}")
        
        return True
        
    except Exception as e:
        print(f"✗ 合并过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = merge_datasets_manual()
    sys.exit(0 if success else 1)
