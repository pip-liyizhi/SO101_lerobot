#!/usr/bin/env python3
"""
修复 parquet 文件，添加图像列的视频路径引用
"""

import pandas as pd
import numpy as np
import sys
from pathlib import Path

def fix_parquet_video_columns(dataset_path: Path, backup: bool = True):
    """在 parquet 文件中添加图像列的视频路径引用"""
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
                backup_file = parquet_file.with_suffix(".parquet.backup2")
                if not backup_file.exists():
                    import shutil
                    shutil.copy2(parquet_file, backup_file)
            
            # 读取 parquet
            df = pd.read_parquet(parquet_file)
            
            # 获取 chunk 和 file 索引（从路径中提取）
            # 路径格式: data/chunk-000/file-000.parquet
            chunk_idx = None
            file_idx = None
            parts = parquet_file.parts
            for i, part in enumerate(parts):
                if part.startswith("chunk-"):
                    chunk_idx = part.replace("chunk-", "")
                if part.startswith("file-") and part.endswith(".parquet"):
                    file_idx = part.replace("file-", "").replace(".parquet", "")
            
            if chunk_idx is None or file_idx is None:
                print(f"警告: 无法从路径提取索引: {parquet_file}")
                continue
            
            # 移除图像列（LeRobot 会通过 video_keys 自动从视频文件加载）
            # 图像特征不应该在 parquet 中，而是在 info.json 中定义为 video 类型
            image_columns = [
                "observation.images.base_0_rgb",
                "observation.images.left_wrist_0_rgb",
                "observation.images.right_wrist_0_rgb",
            ]
            
            # 移除图像列（如果存在）
            existing_image_cols = [col for col in image_columns if col in df.columns]
            if existing_image_cols:
                df = df.drop(columns=existing_image_cols)
                print(f"  移除图像列: {existing_image_cols} (LeRobot 会从视频文件自动加载)")
            
            # 确保数据类型为 float32
            if 'observation.state' in df.columns:
                df['observation.state'] = df['observation.state'].apply(
                    lambda x: np.array(x, dtype=np.float32).tolist() 
                    if isinstance(x, (list, np.ndarray)) else x
                )
            if 'action' in df.columns:
                df['action'] = df['action'].apply(
                    lambda x: np.array(x, dtype=np.float32).tolist() 
                    if isinstance(x, (list, np.ndarray)) else x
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
        print("使用方法: python fix_parquet_video_columns.py <dataset_path1> [dataset_path2] ...")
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
        
        success = fix_parquet_video_columns(dataset_path, backup=True)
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
