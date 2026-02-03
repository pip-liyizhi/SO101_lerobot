#!/usr/bin/env python3
"""
验证修复后的数据集是否符合 Pi 0.5 要求
"""

import json
import sys
from pathlib import Path
import pandas as pd
import numpy as np

def verify_dataset(dataset_path: Path) -> dict:
    """验证数据集"""
    result = {
        "path": str(dataset_path),
        "valid": False,
        "errors": [],
        "warnings": [],
        "info": {}
    }
    
    if not dataset_path.exists():
        result["errors"].append("数据集路径不存在")
        return result
    
    # 检查 info.json
    info_file = dataset_path / "meta" / "info.json"
    if not info_file.exists():
        result["errors"].append("缺少 meta/info.json")
        return result
    
    try:
        with open(info_file, 'r') as f:
            info = json.load(f)
    except Exception as e:
        result["errors"].append(f"无法读取 info.json: {e}")
        return result
    
    # 检查必需的特征
    features = info.get("features", {})
    
    # Pi 0.5 需要的输入特征
    required_input = {
        "observation.images.base_0_rgb": {"shape": [224, 224, 3]},
        "observation.images.left_wrist_0_rgb": {"shape": [224, 224, 3]},
        "observation.images.right_wrist_0_rgb": {"shape": [224, 224, 3]},
        "observation.state": {"shape": [32]},
    }
    
    # Pi 0.5 需要的输出特征
    required_output = {
        "action": {"shape": [32]},
    }
    
    # 检查输入特征
    for feature_name, feature_spec in required_input.items():
        if feature_name not in features:
            result["errors"].append(f"缺少输入特征: {feature_name}")
        else:
            feature = features[feature_name]
            if feature.get("shape") != feature_spec["shape"]:
                result["warnings"].append(
                    f"特征 {feature_name} 形状不匹配: "
                    f"期望 {feature_spec['shape']}, 实际 {feature.get('shape')}"
                )
    
    # 检查输出特征
    for feature_name, feature_spec in required_output.items():
        if feature_name not in features:
            result["errors"].append(f"缺少输出特征: {feature_name}")
        else:
            feature = features[feature_name]
            if feature.get("shape") != feature_spec["shape"]:
                result["warnings"].append(
                    f"特征 {feature_name} 形状不匹配: "
                    f"期望 {feature_spec['shape']}, 实际 {feature.get('shape')}"
                )
    
    # 检查 parquet 文件
    data_dir = dataset_path / "data"
    if data_dir.exists():
        parquet_files = list(data_dir.rglob("*.parquet"))
        if parquet_files:
            try:
                df = pd.read_parquet(parquet_files[0])
                result["info"]["columns"] = list(df.columns)
                result["info"]["num_rows"] = len(df)
                
                # 注意: LeRobot v3.0 格式中，图像数据通过视频文件存储
                # parquet 文件中不包含图像列，图像通过 video_key 引用
                # 所以这里只检查 state 和 action
                
                if "action" not in df.columns:
                    result["errors"].append("Parquet 文件中缺少列: action")
                
                # 检查数据维度
                if "observation.state" in df.columns and len(df) > 0:
                    state_sample = df.iloc[0]["observation.state"]
                    state_len = len(state_sample) if isinstance(state_sample, (list, np.ndarray)) else 1
                    if state_len != 32:
                        result["warnings"].append(
                            f"observation.state 维度不正确: 期望 32, 实际 {state_len}"
                        )
                
                if "action" in df.columns and len(df) > 0:
                    action_sample = df.iloc[0]["action"]
                    action_len = len(action_sample) if isinstance(action_sample, (list, np.ndarray)) else 1
                    if action_len != 32:
                        result["warnings"].append(
                            f"action 维度不正确: 期望 32, 实际 {action_len}"
                        )
                
            except Exception as e:
                result["errors"].append(f"无法读取 parquet 文件: {e}")
        else:
            result["errors"].append("没有找到 parquet 文件")
    else:
        result["errors"].append("缺少 data/ 目录")
    
    result["valid"] = len(result["errors"]) == 0
    return result

def main():
    if len(sys.argv) < 2:
        print("使用方法: python verify_pi05_dataset.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = sys.argv[1:]
    all_valid = True
    
    for dataset_path_str in dataset_paths:
        dataset_path = Path(dataset_path_str)
        print("=" * 80)
        print(f"验证数据集: {dataset_path.name}")
        print("=" * 80)
        
        result = verify_dataset(dataset_path)
        
        if result["valid"]:
            print("✓ 数据集符合 Pi 0.5 要求")
        else:
            print("✗ 数据集不符合 Pi 0.5 要求")
            all_valid = False
        
        if result["info"]:
            print("\n数据集信息:")
            for key, value in result["info"].items():
                print(f"  {key}: {value}")
        
        if result["warnings"]:
            print("\n警告:")
            for warning in result["warnings"]:
                print(f"  ⚠ {warning}")
        
        if result["errors"]:
            print("\n错误:")
            for error in result["errors"]:
                print(f"  ✗ {error}")
        
        print()
    
    if all_valid:
        print("=" * 80)
        print("✓ 所有数据集验证通过！")
        print("=" * 80)
        sys.exit(0)
    else:
        print("=" * 80)
        print("✗ 部分数据集验证失败")
        print("=" * 80)
        sys.exit(1)

if __name__ == "__main__":
    main()
