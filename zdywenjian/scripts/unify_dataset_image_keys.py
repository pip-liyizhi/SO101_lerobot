#!/usr/bin/env python3
"""
统一数据集的图像键名，将 base_0_rgb/left_wrist_0_rgb/right_wrist_0_rgb 映射为 front/side/top
以匹配其他数据集格式
"""

import sys
import json
import shutil
from pathlib import Path
import pandas as pd

# 图像键名映射：从旧键名到新键名
KEY_MAPPING = {
    "observation.images.base_0_rgb": "observation.images.front",
    "observation.images.left_wrist_0_rgb": "observation.images.side", 
    "observation.images.right_wrist_0_rgb": "observation.images.top",
}

def unify_image_keys(dataset_path: Path):
    """统一单个数据集的图像键名"""
    print(f"\n处理: {dataset_path.name}")
    
    # 1. 修复 info.json
    info_path = dataset_path / "meta" / "info.json"
    if info_path.exists():
        with open(info_path, 'r') as f:
            info = json.load(f)
        
        features = info.get('features', {})
        modified = False
        
        # 重命名图像特征键
        for old_key, new_key in KEY_MAPPING.items():
            if old_key in features:
                features[new_key] = features.pop(old_key)
                modified = True
                print(f"  ✓ info.json: {old_key} -> {new_key}")
        
        if modified:
            # 备份
            backup_path = info_path.with_suffix('.json.bak2')
            if not backup_path.exists():
                shutil.copy2(info_path, backup_path)
            
            # 保存
            with open(info_path, 'w') as f:
                json.dump(info, f, indent=2)
            print(f"  ✓ 已更新 info.json")
    
    # 2. 修复 episodes 文件
    episodes_dir = dataset_path / "meta" / "episodes"
    if episodes_dir.exists():
        for chunk_dir in sorted(episodes_dir.glob("chunk-*")):
            for file_path in sorted(chunk_dir.glob("file-*.parquet")):
                try:
                    df = pd.read_parquet(file_path)
                    modified = False
                    
                    # 重命名列
                    for old_key, new_key in KEY_MAPPING.items():
                        old_prefix = f"videos/{old_key}/"
                        new_prefix = f"videos/{new_key}/"
                        
                        for col in list(df.columns):
                            if col.startswith(old_prefix):
                                new_col = col.replace(old_prefix, new_prefix)
                                df = df.rename(columns={col: new_col})
                                modified = True
                                print(f"  ✓ episodes: {col} -> {new_col}")
                    
                    if modified:
                        # 备份
                        backup_path = file_path.with_suffix('.parquet.bak2')
                        if not backup_path.exists():
                            shutil.copy2(file_path, backup_path)
                        
                        # 保存
                        df.to_parquet(file_path, index=False)
                        print(f"  ✓ 已更新 {file_path.name}")
                except Exception as e:
                    print(f"  ✗ 处理 {file_path.name} 时出错: {e}")
    
    # 3. 重命名视频目录
    videos_dir = dataset_path / "videos"
    if videos_dir.exists():
        for old_key, new_key in KEY_MAPPING.items():
            old_video_dir = videos_dir / old_key
            new_video_dir = videos_dir / new_key
            if old_video_dir.exists() and not new_video_dir.exists():
                old_video_dir.rename(new_video_dir)
                print(f"  ✓ 重命名视频目录: {old_key} -> {new_key}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python unify_dataset_image_keys.py <dataset_path>")
        sys.exit(1)
    
    dataset_path = Path(sys.argv[1])
    
    print("=" * 60)
    print("统一数据集图像键名")
    print("=" * 60)
    print(f"映射关系:")
    for old, new in KEY_MAPPING.items():
        print(f"  {old} -> {new}")
    print("=" * 60)
    
    unify_image_keys(dataset_path)
    
    print("\n" + "=" * 60)
    print("完成！")
    print("=" * 60)
