#!/usr/bin/env python3
"""
修复 stats.json 中 observation.state 的维度问题
将 6 维统计信息扩展到 32 维（后 26 维都是 0）
"""

import json
import sys
from pathlib import Path

def fix_stats_json_dimension(dataset_path: Path, feature_name: str, target_dim: int, backup: bool = True):
    """修复 stats.json 中指定特征的维度"""
    stats_file = dataset_path / "meta" / "stats.json"
    
    if not stats_file.exists():
        print(f"✗ 找不到 stats.json: {stats_file}")
        return False
    
    # 备份
    if backup:
        backup_file = stats_file.with_suffix(f".json.backup_{feature_name}_dim")
        if not backup_file.exists():
            import shutil
            shutil.copy2(stats_file, backup_file)
            print(f"✓ 已备份: {backup_file}")
    
    # 读取 stats.json
    with open(stats_file, 'r') as f:
        stats = json.load(f)
    
    if feature_name not in stats:
        print(f"✗ stats.json 中没有 {feature_name}")
        return False
    
    feature_stats = stats[feature_name]
    
    # 检查当前维度
    first_key = list(feature_stats.keys())[0]
    current_dim = len(feature_stats[first_key])
    
    if current_dim == target_dim:
        print(f"✓ {feature_name} 已经是 {target_dim} 维，无需修复")
        return True
    
    if current_dim != 6:
        print(f"✗ 意外的维度: {current_dim}，期望 6")
        return False
    
    print(f"将 {feature_name} 从 6 维扩展到 {target_dim} 维...")
    
    # 扩展每个统计项
    for stat_key in feature_stats:
        if stat_key == 'count':
            # count 保持不变（标量）
            continue
        
        old_values = feature_stats[stat_key]
        # 前 6 维使用原值，后 (target_dim-6) 维使用 0
        new_values = old_values + [0.0] * (target_dim - 6)
        feature_stats[stat_key] = new_values
    
    # 保存
    with open(stats_file, 'w') as f:
        json.dump(stats, f, indent=2)
    
    print(f"✓ 已修复 {feature_name} 的维度（6 → {target_dim}）")
    return True

def fix_stats_json_state_dim(dataset_path: Path, backup: bool = True):
    """修复 stats.json 中 observation.state 的维度（保持向后兼容）"""
    return fix_stats_json_dimension(dataset_path, 'observation.state', 32, backup)

def main():
    if len(sys.argv) < 2:
        print("使用方法: python fix_stats_json_state_dim.py <dataset_path1> [dataset_path2] ...")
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
        
        # 修复 observation.state 和 action 的维度
        success1 = fix_stats_json_dimension(dataset_path, 'observation.state', 32, backup=True)
        success2 = fix_stats_json_dimension(dataset_path, 'action', 32, backup=False)  # 不重复备份
        success = success1 and success2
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
