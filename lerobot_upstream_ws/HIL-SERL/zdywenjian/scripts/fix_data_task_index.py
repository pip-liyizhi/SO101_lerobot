#!/usr/bin/env python3
"""
修复数据集的 data parquet 文件，添加缺失的 task_index 列
"""

import sys
from pathlib import Path
import pandas as pd

def fix_data_task_index(dataset_path: Path, default_task_index: int = 0):
    """修复单个数据集的数据文件，添加 task_index 列"""
    data_dir = dataset_path / "data"
    if not data_dir.exists():
        print(f"  ⚠ {data_dir} 不存在，跳过")
        return False
    
    modified = False
    found_files = False
    
    # 查找所有 data parquet 文件
    for chunk_dir in sorted(data_dir.glob("chunk-*")):
        for file_path in sorted(chunk_dir.glob("file-*.parquet")):
            found_files = True
            try:
                df = pd.read_parquet(file_path)
                
                # 检查是否需要添加 task_index
                if "task_index" not in df.columns:
                    # 添加 task_index 列，默认值为 0
                    df["task_index"] = default_task_index
                    print(f"  ✓ 添加 task_index={default_task_index} 到 {file_path.name}")
                    
                    # 备份原文件
                    backup_path = file_path.with_suffix('.parquet.bak')
                    if not backup_path.exists():
                        df_backup = pd.read_parquet(file_path)
                        df_backup.to_parquet(backup_path)
                    
                    # 保存修复后的文件
                    df.to_parquet(file_path, index=False)
                    modified = True
            except Exception as e:
                print(f"  ✗ 处理 {file_path.name} 时出错: {e}")
                import traceback
                traceback.print_exc()
    
    if not found_files:
        print(f"  ⚠ 未找到 data parquet 文件")
    
    return modified

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python fix_data_task_index.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = [Path(p) for p in sys.argv[1:]]
    
    print("=" * 60)
    print("修复数据集 data 文件的 task_index 列")
    print("=" * 60)
    
    for i, dataset_path in enumerate(dataset_paths, 1):
        print(f"\n[{i}/{len(dataset_paths)}] 处理: {dataset_path.name}")
        fix_data_task_index(dataset_path)
    
    print("\n" + "=" * 60)
    print("修复完成！")
    print("=" * 60)
