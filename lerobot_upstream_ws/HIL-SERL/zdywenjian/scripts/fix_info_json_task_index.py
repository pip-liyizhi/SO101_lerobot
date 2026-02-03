#!/usr/bin/env python3
"""
在 info.json 中添加 task_index 特征定义
"""

import json
import sys
from pathlib import Path

def fix_info_json_task_index(dataset_path: Path, backup: bool = True):
    """在 info.json 中添加 task_index 特征定义"""
    info_file = dataset_path / "meta" / "info.json"
    
    if not info_file.exists():
        print(f"✗ 找不到 info.json: {info_file}")
        return False
    
    # 备份
    if backup:
        backup_file = info_file.with_suffix(".json.backup_task_index")
        if not backup_file.exists():
            import shutil
            shutil.copy2(info_file, backup_file)
            print(f"✓ 已备份: {backup_file}")
    
    # 读取 info.json
    with open(info_file, 'r') as f:
        info = json.load(f)
    
    # 检查是否已有 task_index
    if 'task_index' in info.get('features', {}):
        print(f"✓ task_index 已存在于 info.json")
        return True
    
    # 添加 task_index 到 features
    if 'features' not in info:
        info['features'] = {}
    
    # 添加 task_index（格式与其他元数据字段一致）
    info['features']['task_index'] = {
        "dtype": "int64",
        "shape": [1]
    }
    
    # 保存
    with open(info_file, 'w') as f:
        json.dump(info, f, indent=2)
    
    print(f"✓ 已添加 task_index 到 info.json")
    return True

def main():
    if len(sys.argv) < 2:
        print("使用方法: python fix_info_json_task_index.py <dataset_path1> [dataset_path2] ...")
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
        
        success = fix_info_json_task_index(dataset_path, backup=True)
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
