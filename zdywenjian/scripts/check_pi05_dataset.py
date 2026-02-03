#!/usr/bin/env python3
"""
检查数据集是否符合 Pi 0.5 训练要求
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any

def check_dataset_structure(dataset_path: Path) -> Dict[str, Any]:
    """检查数据集结构"""
    result = {
        "path": str(dataset_path),
        "exists": dataset_path.exists(),
        "errors": [],
        "warnings": [],
        "info": {},
        "compatible": False
    }
    
    if not result["exists"]:
        result["errors"].append(f"数据集路径不存在: {dataset_path}")
        return result
    
    # 检查必要的文件
    info_file = dataset_path / "info.json"
    meta_file = dataset_path / "meta.json"
    config_file = dataset_path / "config.json"
    
    # 检查 info.json
    if info_file.exists():
        try:
            with open(info_file, 'r') as f:
                info_data = json.load(f)
            result["info"]["info.json"] = info_data
        except Exception as e:
            result["errors"].append(f"无法读取 info.json: {e}")
    else:
        result["warnings"].append("缺少 info.json 文件")
    
    # 检查 meta.json
    if meta_file.exists():
        try:
            with open(meta_file, 'r') as f:
                meta_data = json.load(f)
            result["info"]["meta.json"] = meta_data
        except Exception as e:
            result["warnings"].append(f"无法读取 meta.json: {e}")
    
    # 检查 config.json
    if config_file.exists():
        try:
            with open(config_file, 'r') as f:
                config_data = json.load(f)
            result["info"]["config.json"] = config_data
        except Exception as e:
            result["warnings"].append(f"无法读取 config.json: {e}")
    
    # 检查数据目录
    data_dir = dataset_path / "data"
    if data_dir.exists():
        # 检查是否有 episode 目录
        episodes = list(data_dir.glob("episode_*"))
        result["info"]["num_episodes"] = len(episodes)
        
        if len(episodes) == 0:
            result["errors"].append("数据目录中没有找到 episode_* 目录")
        else:
            # 检查第一个 episode 的结构
            first_episode = episodes[0]
            check_episode_structure(first_episode, result)
    else:
        result["errors"].append("缺少 data/ 目录")
    
    # 判断兼容性
    result["compatible"] = len(result["errors"]) == 0
    
    return result

def check_episode_structure(episode_path: Path, result: Dict[str, Any]):
    """检查单个 episode 的结构"""
    # Pi 0.5 需要的关键字段
    required_fields = {
        "observation.images": ["base_0_rgb", "left_wrist_0_rgb", "right_wrist_0_rgb"],
        "observation.state": True,
        "action": True,
    }
    
    # 检查 episode 文件
    episode_files = list(episode_path.glob("*.json"))
    if not episode_files:
        result["errors"].append(f"Episode {episode_path.name} 中没有找到 JSON 文件")
        return
    
    # 读取第一个 JSON 文件检查结构
    try:
        with open(episode_files[0], 'r') as f:
            episode_data = json.load(f)
        
        # 检查必需的字段
        for field, subfields in required_fields.items():
            if field not in episode_data:
                result["errors"].append(f"缺少必需字段: {field}")
            else:
                if isinstance(subfields, list):
                    # 检查子字段
                    for subfield in subfields:
                        full_field = f"{field}.{subfield}"
                        if subfield not in episode_data[field]:
                            result["warnings"].append(f"缺少可选字段: {full_field}")
                elif isinstance(subfields, bool) and subfields:
                    # 检查字段是否存在且不为空
                    if not episode_data[field]:
                        result["warnings"].append(f"字段 {field} 为空")
        
        # 检查图像文件
        if "observation.images" in episode_data:
            images = episode_data["observation.images"]
            for img_key in ["base_0_rgb", "left_wrist_0_rgb", "right_wrist_0_rgb"]:
                if img_key in images:
                    img_path = episode_path / images[img_key]
                    if not img_path.exists():
                        result["warnings"].append(f"图像文件不存在: {images[img_key]}")
        
        result["info"]["episode_sample"] = {
            "keys": list(episode_data.keys()),
            "has_images": "observation.images" in episode_data,
            "has_state": "observation.state" in episode_data,
            "has_action": "action" in episode_data,
        }
        
    except Exception as e:
        result["errors"].append(f"无法读取 episode 文件: {e}")

def check_pi05_requirements(result: Dict[str, Any]) -> List[str]:
    """检查 Pi 0.5 特定要求"""
    requirements = []
    
    # 检查 config.json 中的特征定义
    if "config.json" in result["info"]:
        config = result["info"]["config.json"]
        
        # Pi 0.5 需要特定的输入特征
        required_input_features = {
            "observation.images.base_0_rgb": {"type": "VISUAL", "shape": [3, 224, 224]},
            "observation.images.left_wrist_0_rgb": {"type": "VISUAL", "shape": [3, 224, 224]},
            "observation.images.right_wrist_0_rgb": {"type": "VISUAL", "shape": [3, 224, 224]},
            "observation.state": {"type": "STATE", "shape": [32]},
        }
        
        required_output_features = {
            "action": {"type": "ACTION", "shape": [32]},
        }
        
        if "input_features" in config:
            input_features = config["input_features"]
            for feature_name, feature_spec in required_input_features.items():
                if feature_name not in input_features:
                    requirements.append(f"缺少输入特征: {feature_name}")
                else:
                    # 检查特征类型和形状
                    actual = input_features[feature_name]
                    if actual.get("type") != feature_spec["type"]:
                        requirements.append(f"特征 {feature_name} 类型不匹配: 期望 {feature_spec['type']}, 实际 {actual.get('type')}")
        
        if "output_features" in config:
            output_features = config["output_features"]
            for feature_name, feature_spec in required_output_features.items():
                if feature_name not in output_features:
                    requirements.append(f"缺少输出特征: {feature_name}")
    
    return requirements

def main():
    if len(sys.argv) < 2:
        print("使用方法: python check_pi05_dataset.py <dataset_path1> [dataset_path2] ...")
        sys.exit(1)
    
    dataset_paths = sys.argv[1:]
    all_results = []
    
    for dataset_path_str in dataset_paths:
        dataset_path = Path(dataset_path_str)
        print("=" * 80)
        print(f"检查数据集: {dataset_path}")
        print("=" * 80)
        
        result = check_dataset_structure(dataset_path)
        all_results.append(result)
        
        # 显示结果
        if result["exists"]:
            print(f"✓ 数据集存在")
            
            if result["info"]:
                print("\n数据集信息:")
                for key, value in result["info"].items():
                    if key != "episode_sample":
                        print(f"  {key}: {value}")
            
            if result["info"].get("episode_sample"):
                print("\nEpisode 样本结构:")
                sample = result["info"]["episode_sample"]
                print(f"  字段: {sample['keys']}")
                print(f"  包含图像: {sample['has_images']}")
                print(f"  包含状态: {sample['has_state']}")
                print(f"  包含动作: {sample['has_action']}")
            
            # 检查 Pi 0.5 特定要求
            pi05_reqs = check_pi05_requirements(result)
            if pi05_reqs:
                print("\nPi 0.5 兼容性检查:")
                for req in pi05_reqs:
                    print(f"  ⚠ {req}")
            
            if result["warnings"]:
                print("\n警告:")
                for warning in result["warnings"]:
                    print(f"  ⚠ {warning}")
            
            if result["errors"]:
                print("\n错误:")
                for error in result["errors"]:
                    print(f"  ✗ {error}")
                print(f"\n✗ 数据集不兼容 Pi 0.5")
            else:
                print(f"\n✓ 数据集兼容 Pi 0.5")
        else:
            print(f"✗ 数据集路径不存在")
        
        print()
    
    # 总结
    print("=" * 80)
    print("总结")
    print("=" * 80)
    compatible_count = sum(1 for r in all_results if r["compatible"])
    total_count = len(all_results)
    print(f"兼容的数据集: {compatible_count}/{total_count}")
    
    if compatible_count < total_count:
        print("\n需要修复的数据集:")
        for result in all_results:
            if not result["compatible"]:
                print(f"  - {result['path']}")
                for error in result["errors"]:
                    print(f"    错误: {error}")

if __name__ == "__main__":
    main()
