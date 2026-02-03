#!/usr/bin/env python3
"""
修复 parquet 文件的数据类型，确保为 float32
"""

import pandas as pd
import numpy as np
import sys
from pathlib import Path

def fix_parquet_dtypes(dataset_path: Path, backup: bool = True):
    """修复 parquet 文件的数据类型"""
    data_dir = dataset_path / "data"
    if not data_dir.exists():
        print(f"警告: 数据目录不存在: {data_dir}")
        return False
    
    # 查找所有 parquet 文件
    parquet_files = list(data_dir.rglob("*.parquet"))
    parquet_files = [f for f in parquet_files if not f.name.endswith(".backup")]
    
    if not parquet_files:
        print(f"警告: 没有找到 parquet 文件")
        return False
    
    print(f"找到 {len(parquet_files)} 个 parquet 文件")
    
    success = True
    for parquet_file in parquet_files:
        try:
            if backup:
                backup_file = parquet_file.with_suffix(".parquet.backup3")
                if not backup_file.exists():
                    import shutil
                    shutil.copy2(parquet_file, backup_file)
            
            # 读取 parquet
            df = pd.read_parquet(parquet_file)
            
            # 修复 observation.state 和 action 的数据类型为 float32
            if 'observation.state' in df.columns:
                df['observation.state'] = df['observation.state'].apply(
                    lambda x: np.array(x, dtype=np.float32).tolist() 
                    if isinstance(x, (list, np.ndarray)) else np.array([x], dtype=np.float32).tolist()
                )
            
            if 'action' in df.columns:
                df['action'] = df['action'].apply(
                    lambda x: np.array(x, dtype=np.float32).tolist() 
                    if isinstance(x, (list, np.ndarray)) else np.array([x], dtype=np.float32).tolist()
                )
            
            # 保存
            df.to_parquet(parquet_file, index=False)
            print(f"✓ 已修复: {parquet_file.name}")
            
        except Exception as e:
            print(f"✗ 修复失败 {parquet_file}: {e}")
            success = False
    
    return success

def main():
    if len(sys.argv) < 2:
        print("使用方法: python fix_parquet_dtypes.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = sys.argv[1:]
    all_success = True
    
    for dataset_path_str in dataset_paths:
        dataset_path = Path(dataset_path_str)
        print("=" * 80)
        print(f"修复数据集: {dataset_path}")
        print("=" * 80)
        
        if not dataset_path.exists():
            print(f"✗ 数据集路径不存在: {dataset_path}")
            all_success = False
            continue
        
        success = fix_parquet_dtypes(dataset_path, backup=True)
        if not success:
            all_success = False
        
        print()
    
    if all_success:
        print("=" * 80)
        print("✓ 所有数据集修复完成！")
        print("=" * 80)
        sys.exit(0)
    else:
        print("=" * 80)
        print("✗ 部分数据集修复失败")
        print("=" * 80)
        sys.exit(1)

if __name__ == "__main__":
    main()
