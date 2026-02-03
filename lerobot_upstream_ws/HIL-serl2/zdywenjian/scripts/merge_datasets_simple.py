#!/usr/bin/env python3
"""
简单合并9个数据集
"""

import os
import sys
from pathlib import Path

# 设置离线模式
os.environ['HF_HUB_OFFLINE'] = '1'

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_datasets():
    """合并数据集"""
    print("=" * 60)
    print("合并数据集")
    print("=" * 60)
    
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
        try:
            merged_dataset = LeRobotDataset(merged_repo_id, root=None, download_videos=False)
            print(f"✓ 现有数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
            return True
        except Exception as e:
            print(f"✗ 现有数据集无效，将重新合并: {e}")
            import shutil
            shutil.rmtree(merged_path)
    
    # 使用 lerobot_edit_dataset 的合并功能
    try:
        from lerobot.datasets.lerobot_dataset import merge_datasets as lerobot_merge
        from lerobot.datasets.lerobot_dataset import LeRobotDataset
        
        print("加载数据集...")
        datasets = []
        for repo_id in existing_datasets:
            print(f"  加载 {repo_id}...")
            dataset = LeRobotDataset(repo_id, root=None, download_videos=False)
            datasets.append(dataset)
        
        print(f"\n合并 {len(datasets)} 个数据集...")
        
        # 获取输出目录
        root = os.path.expanduser("~/.cache/huggingface/lerobot")
        output_dir = Path(root) / merged_repo_id
        
        # 合并数据集
        merged_dataset = lerobot_merge(
            datasets,
            output_repo_id=merged_repo_id,
            output_dir=output_dir,
        )
        
        print("✓ 数据集合并成功")
        print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
        print(f"✓ 保存位置: {output_dir}")
        
        return True
        
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        print("尝试使用命令行工具...")
        
        # 使用命令行工具
        import subprocess
        import json
        
        repo_ids_str = json.dumps(existing_datasets)
        
        cmd = [
            sys.executable, "-m", "lerobot.scripts.lerobot_edit_dataset",
            "--root", os.path.expanduser("~/.cache/huggingface/lerobot"),
            "--repo_id", merged_repo_id,
            "--operation.type", "merge",
            "--operation.repo_ids", repo_ids_str
        ]
        
        print("执行命令...")
        result = subprocess.run(cmd, capture_output=True, text=True, env=os.environ)
        
        if result.returncode == 0:
            print("✓ 数据集合并成功")
            merged_dataset = LeRobotDataset(merged_repo_id, root=None, download_videos=False)
            print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
            return True
        else:
            print("✗ 合并失败")
            print("标准输出:", result.stdout)
            print("错误输出:", result.stderr)
            return False
            
    except Exception as e:
        print(f"✗ 合并过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = merge_datasets()
    sys.exit(0 if success else 1)
