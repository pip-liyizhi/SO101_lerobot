#!/usr/bin/env python3
"""
使用本地路径合并数据集
"""

import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_datasets_local():
    """使用本地路径合并数据集"""
    print("=" * 60)
    print("合并数据集（本地路径）")
    print("=" * 60)
    
    root = os.path.expanduser("~/.cache/huggingface/lerobot")
    
    # 数据集列表
    dataset_names = [f"my_dataset_round_{i:03d}" for i in range(1, 10)]
    dataset_repo_ids = [f"seeedstudio123/{name}" for name in dataset_names]
    
    # 合并后的数据集名称
    merged_repo_id = "seeedstudio123/hilserl_tomato_to_cup_9rounds"
    merged_path = Path(root) / merged_repo_id
    
    print(f"源数据集数量: {len(dataset_repo_ids)}")
    print(f"合并后数据集: {merged_repo_id}")
    print()
    
    # 检查数据集路径
    existing_paths = []
    total_frames = 0
    total_episodes = 0
    
    for i, name in enumerate(dataset_names):
        dataset_path = Path(root) / f"seeedstudio123/{name}"
        if dataset_path.exists():
            # 尝试读取元数据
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
                print(f"✗ {name}: 无法读取元数据 - {e}")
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
            import shutil
            shutil.rmtree(merged_path)
    
    # 使用 dataset_tools 的合并函数
    try:
        from lerobot.datasets.dataset_tools import merge_datasets
        from lerobot.datasets.lerobot_dataset import LeRobotDataset
        
        print("加载数据集（使用本地路径）...")
        datasets = []
        for dataset_path in existing_paths:
            print(f"  加载 {dataset_path.name}...")
            # 使用本地路径加载
            dataset = LeRobotDataset(
                repo_id=None,
                root=str(dataset_path.parent),
                local_path=str(dataset_path.name),
                download_videos=False
            )
            datasets.append(dataset)
        
        print(f"\n合并 {len(datasets)} 个数据集...")
        
        # 合并数据集
        merged_dataset = merge_datasets(
            datasets,
            output_repo_id=merged_repo_id,
            output_dir=merged_path,
        )
        
        print("✓ 数据集合并成功")
        print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
        print(f"✓ 保存位置: {merged_path}")
        
        return True
        
    except Exception as e:
        print(f"✗ 合并过程出错: {e}")
        import traceback
        traceback.print_exc()
        
        # 尝试使用更简单的方法：直接调用编辑脚本的内部函数
        print("\n尝试使用编辑脚本的内部函数...")
        try:
            from lerobot.scripts.lerobot_edit_dataset import handle_merge
            from lerobot.datasets.lerobot_dataset import LeRobotDataset
            
            # 创建配置对象
            class Config:
                def __init__(self):
                    self.root = root
                    self.repo_id = merged_repo_id
                    self.operation = type('obj', (object,), {
                        'type': 'merge',
                        'repo_ids': dataset_repo_ids
                    })()
            
            config = Config()
            
            # 临时设置离线模式
            old_offline = os.environ.get('HF_HUB_OFFLINE', '0')
            os.environ['HF_HUB_OFFLINE'] = '0'  # 暂时关闭离线模式以加载本地数据集
            
            # 加载数据集（使用本地路径）
            datasets = []
            for dataset_path in existing_paths:
                # 直接使用路径加载
                dataset = LeRobotDataset(
                    repo_id=dataset_path.name,
                    root=str(dataset_path.parent),
                    download_videos=False
                )
                datasets.append(dataset)
            
            # 恢复离线模式设置
            os.environ['HF_HUB_OFFLINE'] = old_offline
            
            # 手动合并
            from lerobot.datasets.dataset_tools import merge_datasets
            merged_dataset = merge_datasets(
                datasets,
                output_repo_id=merged_repo_id,
                output_dir=merged_path,
            )
            
            print("✓ 数据集合并成功")
            print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
            
            return True
            
        except Exception as e2:
            print(f"✗ 备用方法也失败: {e2}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = merge_datasets_local()
    sys.exit(0 if success else 1)
