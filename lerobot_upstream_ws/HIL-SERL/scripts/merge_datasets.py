#!/usr/bin/env python3
"""
合并9个数据集用于HIL-SERL训练
"""

import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_datasets():
    """合并9个数据集"""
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
    
    # 检查数据集是否存在
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    
    existing_datasets = []
    for repo_id in dataset_repo_ids:
        dataset_path = os.path.expanduser(f"~/.cache/huggingface/lerobot/{repo_id}")
        if os.path.exists(dataset_path):
            try:
                dataset = LeRobotDataset(repo_id, root=None, download_videos=False)
                print(f"✓ {repo_id}: {len(dataset)} 帧, {dataset.num_episodes} 回合")
                existing_datasets.append(repo_id)
            except Exception as e:
                print(f"✗ {repo_id}: {e}")
        else:
            print(f"✗ {repo_id}: 路径不存在")
    
    if len(existing_datasets) == 0:
        print("\n✗ 没有找到可用的数据集")
        return False
    
    print(f"\n找到 {len(existing_datasets)} 个数据集，开始合并...")
    
    # 使用 lerobot_edit_dataset 合并
    try:
        from lerobot.scripts.lerobot_edit_dataset import main as edit_main
        import json
        
        # 构建合并命令参数
        operation_config = {
            "type": "merge",
            "repo_ids": existing_datasets
        }
        
        print(f"\n合并配置:")
        print(json.dumps(operation_config, indent=2, ensure_ascii=False))
        print()
        
        # 检查合并后的数据集是否已存在
        merged_path = os.path.expanduser(f"~/.cache/huggingface/lerobot/{merged_repo_id}")
        if os.path.exists(merged_path):
            print(f"⚠️  合并后的数据集已存在: {merged_path}")
            response = input("是否删除并重新合并? (y/n): ")
            if response.lower() == 'y':
                import shutil
                shutil.rmtree(merged_path)
                print("已删除旧数据集")
            else:
                print("使用现有数据集")
                return True
        
        # 使用离线模式合并
        import subprocess
        
        repo_ids_str = "[" + ",".join([f'"{r}"' for r in existing_datasets]) + "]"
        
        env = os.environ.copy()
        env['HF_HUB_OFFLINE'] = '1'
        
        cmd = [
            "python", "-m", "lerobot.scripts.lerobot_edit_dataset",
            "--root", os.path.expanduser("~/.cache/huggingface/lerobot"),
            "--repo_id", merged_repo_id,
            "--operation.type", "merge",
            "--operation.repo_ids", repo_ids_str
        ]
        
        print("执行合并命令（离线模式）...")
        print(" ".join(cmd))
        print()
        
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        
        if result.returncode == 0:
            print("✓ 数据集合并成功")
            
            # 验证合并后的数据集
            merged_dataset = LeRobotDataset(merged_repo_id, root=None, download_videos=False)
            print(f"✓ 合并后数据集: {len(merged_dataset)} 帧, {merged_dataset.num_episodes} 回合")
            
            return True
        else:
            print("✗ 合并失败")
            print("标准输出:")
            print(result.stdout)
            print("错误输出:")
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"✗ 合并过程出错: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = merge_datasets()
    sys.exit(0 if success else 1)
