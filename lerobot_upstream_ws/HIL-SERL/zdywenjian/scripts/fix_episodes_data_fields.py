#!/usr/bin/env python3
"""
修复数据集的 episodes 文件，添加缺失的 data/chunk_index、data/file_index、
meta/episodes/chunk_index 和 meta/episodes/file_index 字段
"""

import sys
from pathlib import Path
import pandas as pd

def fix_episodes_data_fields(dataset_path: Path):
    """修复单个数据集的 episodes 文件"""
    episodes_dir = dataset_path / "meta" / "episodes"
    if not episodes_dir.exists():
        print(f"  ⚠ {episodes_dir} 不存在，跳过")
        return False
    
    modified = False
    found_files = False
    
    # 查找所有 episodes parquet 文件
    for chunk_dir in sorted(episodes_dir.glob("chunk-*")):
        for file_path in sorted(chunk_dir.glob("file-*.parquet")):
            found_files = True
            try:
                df = pd.read_parquet(file_path)
                
                # 从文件路径提取 chunk_index 和 file_index
                chunk_idx = int(chunk_dir.name.split("-")[1])
                file_idx = int(file_path.stem.split("-")[1])
                
                # 检查并添加缺失的字段
                needs_fix = False
                
                if "data/chunk_index" not in df.columns:
                    df["data/chunk_index"] = chunk_idx
                    needs_fix = True
                    print(f"  ✓ 添加 data/chunk_index={chunk_idx} 到 {file_path.name}")
                if "data/file_index" not in df.columns:
                    df["data/file_index"] = file_idx
                    needs_fix = True
                    print(f"  ✓ 添加 data/file_index={file_idx} 到 {file_path.name}")
                if "meta/episodes/chunk_index" not in df.columns:
                    df["meta/episodes/chunk_index"] = chunk_idx
                    needs_fix = True
                    print(f"  ✓ 添加 meta/episodes/chunk_index={chunk_idx} 到 {file_path.name}")
                if "meta/episodes/file_index" not in df.columns:
                    df["meta/episodes/file_index"] = file_idx
                    needs_fix = True
                    print(f"  ✓ 添加 meta/episodes/file_index={file_idx} 到 {file_path.name}")
                
                if needs_fix:
                    # 备份原文件
                    backup_path = file_path.with_suffix('.parquet.bak')
                    if not backup_path.exists():
                        # 重新读取以备份（在修改前）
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
        print(f"  ⚠ 未找到 episodes parquet 文件")
    
    return modified

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python fix_episodes_data_fields.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = [Path(p) for p in sys.argv[1:]]
    
    print("=" * 60)
    print("修复数据集 episodes 文件的字段")
    print("=" * 60)
    
    for i, dataset_path in enumerate(dataset_paths, 1):
        print(f"\n[{i}/{len(dataset_paths)}] 处理: {dataset_path.name}")
        fix_episodes_data_fields(dataset_path)
    
    print("\n" + "=" * 60)
    print("修复完成！")
    print("=" * 60)
