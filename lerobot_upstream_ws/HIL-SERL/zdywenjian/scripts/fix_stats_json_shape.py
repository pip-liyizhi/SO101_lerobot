#!/usr/bin/env python3
"""
修复数据集的 stats.json，将图像统计值从 (3,) 转换为 (3,1,1)
并统一图像键名为 front/side/top
"""

import sys
import json
import shutil
from pathlib import Path

# 图像键名映射
KEY_MAPPING = {
    "observation.images.base_0_rgb": "observation.images.front",
    "observation.images.left_wrist_0_rgb": "observation.images.side", 
    "observation.images.right_wrist_0_rgb": "observation.images.top",
}

def reshape_stat_value(value):
    """将 (3,) 形状的值转换为 (3,1,1)"""
    if isinstance(value, list) and len(value) == 3 and all(isinstance(x, (int, float)) for x in value):
        # 转换为 (3,1,1) 形状：[[[v0]], [[v1]], [[v2]]]
        return [[[value[0]]], [[value[1]]], [[value[2]]]]
    return value

def fix_stats_json(dataset_path: Path):
    """修复单个数据集的 stats.json"""
    stats_path = dataset_path / "meta" / "stats.json"
    if not stats_path.exists():
        print(f"  ⚠ {stats_path} 不存在")
        return False
    
    with open(stats_path, 'r') as f:
        stats = json.load(f)
    
    modified = False
    
    # 获取总帧数（从 observation.state 或其他特征）
    total_frames = None
    for key in ['observation.state', 'action', 'index', 'timestamp']:
        if key in stats and 'count' in stats[key]:
            total_frames = stats[key]['count']
            break
    
    if total_frames is None:
        print(f"  ⚠ 无法确定总帧数，跳过")
        return False
    
    # 重命名图像键并修复形状
    for old_key, new_key in KEY_MAPPING.items():
        if old_key in stats:
            # 重命名键
            stats[new_key] = stats.pop(old_key)
            modified = True
            print(f"  ✓ 重命名: {old_key} -> {new_key}")
            
            # 修复统计值的形状
            for stat_key in ['mean', 'std', 'min', 'max']:
                if stat_key in stats[new_key]:
                    old_value = stats[new_key][stat_key]
                    new_value = reshape_stat_value(old_value)
                    if new_value != old_value:
                        stats[new_key][stat_key] = new_value
                        modified = True
                        print(f"    ✓ 修复 {stat_key} 形状: (3,) -> (3,1,1)")
    
    # 也检查新键名是否已经存在但形状不对或缺少 count
    for new_key in KEY_MAPPING.values():
        if new_key in stats:
            # 修复形状
            for stat_key in ['mean', 'std', 'min', 'max']:
                if stat_key in stats[new_key]:
                    old_value = stats[new_key][stat_key]
                    new_value = reshape_stat_value(old_value)
                    if new_value != old_value:
                        stats[new_key][stat_key] = new_value
                        modified = True
                        print(f"    ✓ 修复 {new_key}.{stat_key} 形状: (3,) -> (3,1,1)")
            
            # 添加 count 字段（如果缺失）
            if 'count' not in stats[new_key]:
                stats[new_key]['count'] = total_frames
                modified = True
                print(f"    ✓ 添加 count={total_frames} 到 {new_key}")
    
    if modified:
        # 备份
        backup_path = stats_path.with_suffix('.json.bak3')
        if not backup_path.exists():
            shutil.copy2(stats_path, backup_path)
        
        # 保存
        with open(stats_path, 'w') as f:
            json.dump(stats, f, indent=2)
        print(f"  ✓ 已更新 stats.json")
        return True
    else:
        print(f"  ✓ 格式已正确，无需修改")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python fix_stats_json_shape.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = [Path(p) for p in sys.argv[1:]]
    
    print("=" * 60)
    print("修复数据集 stats.json 的形状和键名")
    print("=" * 60)
    
    for i, dataset_path in enumerate(dataset_paths, 1):
        print(f"\n[{i}/{len(dataset_paths)}] 处理: {dataset_path.name}")
        fix_stats_json(dataset_path)
    
    print("\n" + "=" * 60)
    print("修复完成！")
    print("=" * 60)
