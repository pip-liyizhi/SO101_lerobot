#!/usr/bin/env python3
"""
直接合并9个数据集用于HIL-SERL训练
"""

import os
import sys
import shutil
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_datasets_direct():
    """直接合并数据集"""
    print("=" * 60)
    print("合并数据集（直接方式）")
    print("=" * 60)
    
    # 设置离线模式
    os.environ['HF_HUB_OFFLINE'] = '1'
    
    # 数据集列表
    dataset_repo_ids = [
        f"seeedstudio123/my_dataset_round_{i:03d}" for i in range(1, 10)
    ]
    
    # 合并后的数据集名称
    merged_repo_id = "seeedstudio123/hilserl_tomato_to_cup_9rounds"
    
    print(f"源数据集数量: {len(dataset_repo_ids)}")
    print(f"合并后数据集: {merged_repo_id}")
    print()
    
    # 检查数据集
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    
    existing_datasets = []
    total_frames = 0
    total_episodes = 0
    
    for repo_id in dataset_repo_ids:
        dataset_path = os.path.expanduser(f"~/.cache/huggingface/lerobot/{repo_id}")
        if os.path.exists(dataset_path):
            try:
                dataset = LeRobotDataset(repo_id, root=None, download_videos=False)
                frames = len(dataset)
                episodes = dataset.num_episodes
                print(f"✓ {repo_id}: {frames} 帧, {episodes} 回合")
                existing_datasets.append(repo_id)
                total_frames += frames
                total_episodes += episodes
            except Exception as e:
                print(f"✗ {repo_id}: {e}")
        else:
            print(f"✗ {repo_id}: 路径不存在")
    
    if len(existing_datasets) == 0:
        print("\n✗ 没有找到可用的数据集")
        return False
    
    print(f"\n找到 {len(existing_datasets)} 个数据集")
    print(f"总计: {total_frames} 帧, {total_episodes} 回合")
    print()
    
    # 检查合并后的数据集是否已存在
    merged_path = os.path.expanduser(f"~/.cache/huggingface/lerobot/{merged_repo_id}")
    if os.path.exists(merged_path):
        print(f"⚠️  合并后的数据集已存在: {merged_path}")
        response = input("是否删除并重新合并? (y/n): ")
        if response.lower() == 'y':
            shutil.rmtree(merged_path)
            print("已删除旧数据集")
        else:
            print("使用现有数据集")
            # 验证现有数据集
            try:
                merged_dataset = LeRobotDataset(merged_repo_id, root=None, download_videos=False)
                print(f"✓ 现有数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
                return True
            except Exception as e:
                print(f"✗ 现有数据集无效: {e}")
                return False
    
    # 使用 lerobot_edit_dataset 的合并功能
    try:
        from lerobot.datasets.lerobot_dataset import merge_datasets as lerobot_merge
        
        print("开始合并数据集...")
        
        # 创建合并后的数据集目录
        os.makedirs(merged_path, exist_ok=True)
        
        # 使用 LeRobot 的合并功能
        # 注意：需要直接调用底层合并函数
        from lerobot.datasets.lerobot_dataset import LeRobotDataset
        
        # 加载所有数据集
        datasets = []
        for repo_id in existing_datasets:
            print(f"  加载 {repo_id}...")
            dataset = LeRobotDataset(repo_id, root=None, download_videos=False)
            datasets.append(dataset)
        
        print(f"\n合并 {len(datasets)} 个数据集...")
        
        # 使用 LeRobot 的合并方法
        # 这个方法会合并所有数据集到一个新的数据集
        merged_dataset = LeRobotDataset.merge(datasets, merged_repo_id, root=None)
        
        print("✓ 数据集合并成功")
        print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
        
        return True
        
    except AttributeError:
        # 如果没有 merge 方法，使用编辑脚本的合并逻辑
        print("使用编辑脚本的合并逻辑...")
        
        try:
            from lerobot.scripts.lerobot_edit_dataset import handle_merge
            from lerobot.datasets.lerobot_dataset import LeRobotDatasetEditConfig
            
            # 创建配置
            class MergeConfig:
                def __init__(self):
                    self.root = os.path.expanduser("~/.cache/huggingface/lerobot")
                    self.repo_id = merged_repo_id
                    self.operation = type('obj', (object,), {
                        'type': 'merge',
                        'repo_ids': existing_datasets
                    })()
            
            config = MergeConfig()
            handle_merge(config)
            
            # 验证合并后的数据集
            merged_dataset = LeRobotDataset(merged_repo_id, root=None, download_videos=False)
            print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
            
            return True
            
        except Exception as e:
            print(f"✗ 合并失败: {e}")
            import traceback
            traceback.print_exc()
            return False
            
    except Exception as e:
        print(f"✗ 合并过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = merge_datasets_direct()
    sys.exit(0 if success else 1)
