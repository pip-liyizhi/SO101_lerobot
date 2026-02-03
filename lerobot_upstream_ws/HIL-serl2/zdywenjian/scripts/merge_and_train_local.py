#!/usr/bin/env python3
"""
合并9个本地数据集并启动预训练
所有数据都在本地，不需要访问huggingface
"""

import sys
import os
from pathlib import Path
import shutil

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def merge_and_train():
    """合并数据集并启动训练"""
    print("=" * 70)
    print("合并本地数据集并启动预训练")
    print("=" * 70)
    
    root = Path("/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123")
    
    # 检查9个数据集
    good_datasets = []
    for i in range(1, 10):
        dataset_name = f"my_dataset_round_{i:03d}"
        dataset_path = root / dataset_name
        
        if dataset_path.exists():
            info_path = dataset_path / "meta" / "info.json"
            data_dir = dataset_path / "data"
            
            if info_path.exists() and data_dir.exists():
                parquet_files = list(data_dir.glob("**/*.parquet"))
                if len(parquet_files) > 0:
                    good_datasets.append((f"seeedstudio123/{dataset_name}", dataset_path))
    
    if len(good_datasets) == 0:
        print("❌ 没有找到完好的数据集")
        return False
    
    print(f"\n找到 {len(good_datasets)} 个完好的数据集:")
    for repo_id, path in good_datasets:
        print(f"  ✅ {repo_id}")
    
    # 合并数据集
    merged_repo_id = "seeedstudio123/hilserl_tomato_to_cup_9rounds"
    merged_path = root / "hilserl_tomato_to_cup_9rounds"
    
    # 删除不完整的合并数据集
    if merged_path.exists():
        data_files = list((merged_path / "data").glob("**/*.parquet"))
        if len(data_files) == 0:
            print(f"\n删除不完整的合并数据集...")
            shutil.rmtree(merged_path)
    
    print(f"\n开始合并数据集（使用本地数据，不访问网络）...")
    
    try:
        # 导入必要的模块
        from lerobot.robots import so101_follower
        from lerobot.teleoperators import so101_leader
        from lerobot.cameras import opencv
        from lerobot.datasets.aggregate import aggregate_datasets
        
        repo_ids = [repo_id for repo_id, _ in good_datasets]
        roots_list = [root] * len(good_datasets)
        
        aggregate_datasets(
            repo_ids=repo_ids,
            aggr_repo_id=merged_repo_id,
            roots=roots_list,
            aggr_root=merged_path,
        )
        
        print("✅ 数据集合并成功！")
        
        # 验证
        from lerobot.datasets.utils import load_info
        info = load_info(merged_path)
        frames = info.get('total_frames', 0)
        episodes = info.get('total_episodes', 0)
        print(f"合并后: {frames} 帧, {episodes} 回合")
        
        # 检查数据文件
        data_files = list((merged_path / "data").glob("**/*.parquet"))
        print(f"数据文件数: {len(data_files)}")
        
        if len(data_files) == 0:
            print("❌ 警告: 合并后没有数据文件！")
            return False
        
        print("\n✅ 数据集合并完成，可以开始训练了！")
        return True
        
    except Exception as e:
        print(f"❌ 合并失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = merge_and_train()
    sys.exit(0 if success else 1)
