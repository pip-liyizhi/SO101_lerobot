#!/usr/bin/env python3
"""
修复 parquet 文件，只保留 LeRobot 需要的列
"""

import pandas as pd
import numpy as np
import json
import sys
from pathlib import Path

def fix_parquet_columns(dataset_path: Path, backup: bool = True):
    """修复 parquet 文件，只保留需要的列"""
    data_dir = dataset_path / "data"
    if not data_dir.exists():
        print(f"警告: 数据目录不存在: {data_dir}")
        return False
    
    # 加载 info.json 获取特征定义
    info_file = dataset_path / "meta" / "info.json"
    if not info_file.exists():
        print(f"警告: 找不到 info.json: {info_file}")
        return False
    
    with open(info_file) as f:
        info = json.load(f)
    
    # 获取非视频特征（这些应该在 parquet 中）
    non_video_features = [k for k, v in info.get('features', {}).items() if v.get('dtype') != 'video']
    
    # LeRobot 需要的元数据列
    metadata_cols = ['episode_index', 'frame_index', 'timestamp', 'index']
    
    # 需要的列
    required_cols = non_video_features + metadata_cols
    
    # 查找所有 parquet 文件
    parquet_files = list(data_dir.rglob("*.parquet"))
    parquet_files = [f for f in parquet_files if not f.name.endswith(".backup")]
    
    if not parquet_files:
        print(f"警告: 没有找到 parquet 文件")
        return False
    
    print(f"找到 {len(parquet_files)} 个 parquet 文件")
    print(f"需要的列: {required_cols}")
    
    success = True
    for parquet_file in parquet_files:
        try:
            if backup:
                backup_file = parquet_file.with_suffix(".parquet.backup4")
                if not backup_file.exists():
                    import shutil
                    shutil.copy2(parquet_file, backup_file)
            
            # 读取 parquet
            df = pd.read_parquet(parquet_file)
            
            # 检查哪些列存在
            available_cols = [c for c in required_cols if c in df.columns]
            extra_cols = [c for c in df.columns if c not in required_cols]
            
            if extra_cols:
                print(f"  移除额外列: {extra_cols}")
            
            # 只保留需要的列
            df = df[available_cols]
            
            # 使用 PyArrow 创建正确的 schema 并保存
            import pyarrow as pa
            import pyarrow.parquet as pq
            
            # 转换数据为 float32 列表
            def convert_to_float32_list(x):
                if isinstance(x, (list, np.ndarray)):
                    return np.array(x, dtype=np.float32).tolist()
                elif isinstance(x, pd.Series):
                    return np.array(x.values, dtype=np.float32).tolist()
                else:
                    return np.array([x], dtype=np.float32).tolist()
            
            if 'observation.state' in df.columns:
                df['observation.state'] = df['observation.state'].apply(convert_to_float32_list)
            if 'action' in df.columns:
                df['action'] = df['action'].apply(convert_to_float32_list)
            
            # 创建 PyArrow schema
            schema_fields = []
            for col in available_cols:
                if col == 'observation.state':
                    schema_fields.append(pa.field('observation.state', pa.list_(pa.float32(), 32)))
                elif col == 'action':
                    schema_fields.append(pa.field('action', pa.list_(pa.float32(), 32)))
                elif col == 'episode_index':
                    schema_fields.append(pa.field('episode_index', pa.int64()))
                elif col == 'frame_index':
                    schema_fields.append(pa.field('frame_index', pa.int64()))
                elif col == 'timestamp':
                    schema_fields.append(pa.field('timestamp', pa.float32()))
                elif col == 'index':
                    schema_fields.append(pa.field('index', pa.int64()))
            
            schema = pa.schema(schema_fields)
            
            # 转换为 PyArrow Table
            arrays = []
            for col in available_cols:
                if col in ['observation.state', 'action']:
                    arrays.append(pa.array(df[col].tolist(), type=schema.field(col).type))
                else:
                    arrays.append(pa.array(df[col].values, type=schema.field(col).type))
            
            table = pa.Table.from_arrays(arrays, schema=schema)
            
            # 使用 PyArrow 保存
            pq.write_table(table, parquet_file)
            print(f"✓ 已修复: {parquet_file.name} (保留 {len(available_cols)} 列)")
            
        except Exception as e:
            print(f"✗ 修复失败 {parquet_file}: {e}")
            import traceback
            traceback.print_exc()
            success = False
    
    return success

def main():
    if len(sys.argv) < 2:
        print("使用方法: python fix_parquet_columns.py <dataset_path1> [dataset_path2] ...")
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
        
        success = fix_parquet_columns(dataset_path, backup=True)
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
