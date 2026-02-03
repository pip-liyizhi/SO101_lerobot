#!/usr/bin/env python3
"""
修复数据集的 info.json，确保所有数据集格式一致（用于合并）
"""

import json
import sys
from pathlib import Path

def fix_info_json(dataset_path: Path):
    """修复单个数据集的 info.json"""
    info_path = dataset_path / "meta" / "info.json"
    if not info_path.exists():
        print(f"  ⚠ {info_path} 不存在")
        return False
    
    with open(info_path, 'r') as f:
        info = json.load(f)
    
    features = info.get('features', {})
    modified = False
    
    # 修复图像特征的 names 字段
    for img_key in ['observation.images.base_0_rgb', 'observation.images.left_wrist_0_rgb', 'observation.images.right_wrist_0_rgb']:
        if img_key in features:
            if 'names' not in features[img_key]:
                features[img_key]['names'] = ['height', 'width', 'channel']
                modified = True
                print(f"  ✓ 添加 {img_key} 的 names 字段")
    
    # 确保有必要的元数据字段
    required_meta_fields = {
        'episode_index': {'dtype': 'int64', 'shape': [1]},
        'frame_index': {'dtype': 'int64', 'shape': [1]},
        'timestamp': {'dtype': 'float32', 'shape': [1]},
        'index': {'dtype': 'int64', 'shape': [1]},
        'task_index': {'dtype': 'int64', 'shape': [1]},
    }
    
    for field_name, field_def in required_meta_fields.items():
        if field_name not in features:
            features[field_name] = field_def
            modified = True
            print(f"  ✓ 添加 {field_name} 字段")
    
    if modified:
        # 备份原文件
        backup_path = info_path.with_suffix('.json.bak')
        if not backup_path.exists():
            with open(backup_path, 'w') as f:
                json.dump(info, f, indent=2)
        
        # 写入修复后的文件
        with open(info_path, 'w') as f:
            json.dump(info, f, indent=2)
        print(f"  ✓ 已修复并保存: {info_path}")
        return True
    else:
        print(f"  ✓ 格式已正确，无需修改")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python fix_dataset_info_json.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = [Path(p) for p in sys.argv[1:]]
    
    print("=" * 60)
    print("修复数据集 info.json 格式")
    print("=" * 60)
    
    for i, dataset_path in enumerate(dataset_paths, 1):
        print(f"\n[{i}/{len(dataset_paths)}] 处理: {dataset_path.name}")
        fix_info_json(dataset_path)
    
    print("\n" + "=" * 60)
    print("修复完成！")
    print("=" * 60)
