#!/usr/bin/env python3
"""
修复数据集以支持 Pi 0.5 训练
将 SO101 数据集转换为 Pi 0.5 兼容格式
"""

import json
import shutil
import sys
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
import numpy as np

def load_info_json(dataset_path: Path) -> Dict[str, Any]:
    """加载 info.json"""
    info_file = dataset_path / "meta" / "info.json"
    if not info_file.exists():
        raise FileNotFoundError(f"找不到 info.json: {info_file}")
    
    with open(info_file, 'r') as f:
        return json.load(f)

def save_info_json(dataset_path: Path, info: Dict[str, Any]):
    """保存 info.json"""
    info_file = dataset_path / "meta" / "info.json"
    info_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(info_file, 'w') as f:
        json.dump(info, f, indent=2)

def fix_features_for_pi05(info: Dict[str, Any]) -> Dict[str, Any]:
    """修复特征定义以符合 Pi 0.5 要求"""
    features = info.get("features", {})
    
    # Pi 0.5 需要的输入特征
    required_input_features = {
        "observation.images.base_0_rgb": {
            "dtype": "video",
            "shape": [224, 224, 3],  # Pi 0.5 会调整为 [3, 224, 224]
        },
        "observation.images.left_wrist_0_rgb": {
            "dtype": "video",
            "shape": [224, 224, 3],
        },
        "observation.images.right_wrist_0_rgb": {
            "dtype": "video",
            "shape": [224, 224, 3],
        },
        "observation.state": {
            "dtype": "float32",
            "shape": [32],  # Pi 0.5 需要 32 维，需要填充
        },
    }
    
    # Pi 0.5 需要的输出特征
    required_output_features = {
        "action": {
            "dtype": "float32",
            "shape": [32],  # Pi 0.5 需要 32 维，需要填充
        },
    }
    
    # 检查现有特征
    original_features = features.copy()
    
    # 映射图像特征（根据实际数据集调整）
    # 数据集有: front, side, top
    # Pi 0.5 需要: base_0_rgb, left_wrist_0_rgb, right_wrist_0_rgb
    image_mapping = {
        "observation.images.front": "observation.images.base_0_rgb",
        "observation.images.side": "observation.images.left_wrist_0_rgb",
        "observation.images.top": "observation.images.right_wrist_0_rgb",
    }
    
    new_features = {}
    
    # 处理输入特征
    for new_name, new_spec in required_input_features.items():
        # 尝试从原始特征映射
        mapped = False
        for old_name, new_name_mapped in image_mapping.items():
            if new_name_mapped == new_name and old_name in original_features:
                new_features[new_name] = {
                    **original_features[old_name],
                    "shape": new_spec["shape"],
                }
                mapped = True
                break
        
        if not mapped:
            # 如果没有映射，使用默认值（对于缺失的摄像头）
            if "right_wrist" in new_name:
                # 对于 right_wrist，如果没有，使用 base 或创建占位符
                if "observation.images.base_0_rgb" in new_features:
                    new_features[new_name] = new_features["observation.images.base_0_rgb"].copy()
                else:
                    new_features[new_name] = new_spec.copy()
            else:
                new_features[new_name] = new_spec.copy()
    
    # 处理状态特征（需要填充到 32 维）
    if "observation.state" in original_features:
        original_state = original_features["observation.state"]
        new_features["observation.state"] = {
            "dtype": "float32",
            "shape": [32],
            "names": original_state.get("names", []),  # 保留原始名称
            "original_shape": original_state.get("shape", [6]),  # 记录原始维度
        }
    else:
        new_features["observation.state"] = required_input_features["observation.state"].copy()
    
    # 处理动作特征（需要填充到 32 维）
    if "action" in original_features:
        original_action = original_features["action"]
        new_features["action"] = {
            "dtype": "float32",
            "shape": [32],
            "names": original_action.get("names", []),  # 保留原始名称
            "original_shape": original_action.get("shape", [6]),  # 记录原始维度
        }
    else:
        new_features["action"] = required_output_features["action"].copy()
    
    return new_features

def fix_video_directories(dataset_path: Path, backup: bool = True):
    """重命名视频目录以匹配 Pi 0.5 要求"""
    videos_dir = dataset_path / "videos"
    if not videos_dir.exists():
        print(f"警告: videos 目录不存在: {videos_dir}")
        return
    
    # 视频目录映射
    video_mapping = {
        "observation.images.front": "observation.images.base_0_rgb",
        "observation.images.side": "observation.images.left_wrist_0_rgb",
        "observation.images.top": "observation.images.right_wrist_0_rgb",
    }
    
    # 重命名视频目录
    for old_name, new_name in video_mapping.items():
        old_dir = videos_dir / old_name
        new_dir = videos_dir / new_name
        
        if old_dir.exists() and not new_dir.exists():
            if backup:
                # 创建备份（如果需要）
                pass
            old_dir.rename(new_dir)
            print(f"已重命名视频目录: {old_name} -> {new_name}")
        elif old_dir.exists() and new_dir.exists():
            print(f"警告: 目标目录已存在: {new_dir}")
        elif not old_dir.exists():
            print(f"警告: 源目录不存在: {old_dir}")
    
    # 如果没有 right_wrist，创建符号链接或复制
    right_wrist_dir = videos_dir / "observation.images.right_wrist_0_rgb"
    if not right_wrist_dir.exists():
        base_dir = videos_dir / "observation.images.base_0_rgb"
        if base_dir.exists():
            # 创建符号链接（或复制）
            import os
            try:
                os.symlink(base_dir.name, right_wrist_dir)
                print(f"已创建符号链接: {right_wrist_dir} -> {base_dir.name}")
            except OSError:
                # 如果符号链接失败，复制目录
                shutil.copytree(base_dir, right_wrist_dir)
                print(f"已复制视频目录: {base_dir} -> {right_wrist_dir}")

def fix_parquet_files(dataset_path: Path, info: Dict[str, Any], backup: bool = True):
    """修复 parquet 文件中的数据"""
    data_dir = dataset_path / "data"
    if not data_dir.exists():
        print(f"警告: 数据目录不存在: {data_dir}")
        return
    
    # 获取原始特征信息
    original_features = info.get("features", {})
    original_state_shape = original_features.get("observation.state", {}).get("shape", [6])
    original_action_shape = original_features.get("action", {}).get("shape", [6])
    
    # 查找所有 parquet 文件
    parquet_files = list(data_dir.rglob("*.parquet"))
    
    # 过滤掉备份文件
    parquet_files = [f for f in parquet_files if not f.name.endswith(".backup")]
    
    if not parquet_files:
        print(f"警告: 没有找到 parquet 文件")
        return
    
    print(f"找到 {len(parquet_files)} 个 parquet 文件")
    
    for parquet_file in parquet_files:
        if backup:
            backup_file = parquet_file.with_suffix(".parquet.backup")
            if not backup_file.exists():
                shutil.copy2(parquet_file, backup_file)
                print(f"已备份: {backup_file}")
        
        # 读取 parquet 文件
        df = pd.read_parquet(parquet_file)
        
        # 修复列名和填充数据
        new_df = df.copy()
        
        # 注意: LeRobot v3.0 格式中，图像数据通过视频路径引用，不在 parquet 列中
        # 所以这里只需要处理 state 和 action 的填充
        
        # 填充 state 到 32 维
        if "observation.state" in new_df.columns:
            state_data = new_df["observation.state"]
            if len(state_data) > 0 and isinstance(state_data.iloc[0], (list, np.ndarray)):
                # 如果是数组，填充到 32 维
                def pad_state(state):
                    state_arr = np.array(state) if not isinstance(state, np.ndarray) else state
                    if len(state_arr) < 32:
                        padded = np.zeros(32, dtype=np.float32)
                        padded[:len(state_arr)] = state_arr
                        return padded.tolist()
                    elif len(state_arr) > 32:
                        return state_arr[:32].tolist()
                    return state_arr.tolist()
                
                new_df["observation.state"] = new_df["observation.state"].apply(pad_state)
        
        # 填充 action 到 32 维
        if "action" in new_df.columns:
            action_data = new_df["action"]
            if len(action_data) > 0 and isinstance(action_data.iloc[0], (list, np.ndarray)):
                # 如果是数组，填充到 32 维
                def pad_action(action):
                    action_arr = np.array(action) if not isinstance(action, np.ndarray) else action
                    if len(action_arr) < 32:
                        padded = np.zeros(32, dtype=np.float32)
                        padded[:len(action_arr)] = action_arr
                        return padded.tolist()
                    elif len(action_arr) > 32:
                        return action_arr[:32].tolist()
                    return action_arr.tolist()
                
                new_df["action"] = new_df["action"].apply(pad_action)
        
        # 保存修复后的文件
        new_df.to_parquet(parquet_file, index=False)
        print(f"已修复: {parquet_file}")

def main():
    if len(sys.argv) < 2:
        print("使用方法: python fix_pi05_dataset.py <dataset_path1> [dataset_path2] ...")
        print("示例: python fix_pi05_dataset.py '/path/to/dataset'")
        sys.exit(1)
    
    dataset_paths = sys.argv[1:]
    
    for dataset_path_str in dataset_paths:
        dataset_path = Path(dataset_path_str)
        
        if not dataset_path.exists():
            print(f"错误: 数据集路径不存在: {dataset_path}")
            continue
        
        print("=" * 80)
        print(f"修复数据集: {dataset_path}")
        print("=" * 80)
        
        try:
            # 加载原始 info.json
            info = load_info_json(dataset_path)
            print(f"✓ 加载 info.json 成功")
            
            # 修复特征定义
            print("\n修复特征定义...")
            new_features = fix_features_for_pi05(info)
            info["features"] = new_features
            
            # 更新 video_path 模板（如果需要）
            if "video_path" in info:
                # 更新 video_path 中的键名
                old_video_path = info["video_path"]
                new_video_path = old_video_path
                video_key_mapping = {
                    "front": "base_0_rgb",
                    "side": "left_wrist_0_rgb",
                    "top": "right_wrist_0_rgb",
                }
                # 注意: video_path 模板使用 {video_key}，实际键名在视频目录中
                # 这里主要确保特征名称正确即可
                info["video_path"] = new_video_path
            
            print("✓ 特征定义已更新")
            
            # 保存修复后的 info.json
            save_info_json(dataset_path, info)
            print("✓ 已保存修复后的 info.json")
            
            # 修复视频目录
            print("\n修复视频目录...")
            fix_video_directories(dataset_path, backup=True)
            print("✓ 视频目录已修复")
            
            # 修复 parquet 文件
            print("\n修复 parquet 文件...")
            fix_parquet_files(dataset_path, info, backup=True)
            print("✓ Parquet 文件已修复")
            
            print(f"\n✓ 数据集修复完成: {dataset_path}")
            
        except Exception as e:
            print(f"✗ 修复失败: {e}")
            import traceback
            traceback.print_exc()
            continue

if __name__ == "__main__":
    main()
