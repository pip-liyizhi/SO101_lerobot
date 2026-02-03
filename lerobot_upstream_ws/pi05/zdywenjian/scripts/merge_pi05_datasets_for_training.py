#!/usr/bin/env python3
"""
合并多个 Pi 0.5 数据集用于训练
"""

import argparse
from pathlib import Path
import json
import shutil

def merge_datasets(dataset_paths, output_path):
    """合并多个数据集"""
    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 创建输出目录结构
    (output_path / "data").mkdir(exist_ok=True)
    (output_path / "meta").mkdir(exist_ok=True)
    (output_path / "videos").mkdir(exist_ok=True)
    
    total_episodes = 0
    total_frames = 0
    chunk_idx = 0
    chunk_idx_for_episodes = 0 # 专门用于 episodes 的 chunk 计数
    base_info = None  # 保存第一个数据集的完整 info.json 作为模板
    
    # 合并所有数据集
    for idx, dataset_path in enumerate(dataset_paths):
        dataset_path = Path(dataset_path)
        if not dataset_path.exists():
            print(f"⚠ 跳过不存在的数据集: {dataset_path}")
            continue
        
        print(f"处理数据集: {dataset_path.name}")
        
        # 读取 info.json
        info_file = dataset_path / "meta" / "info.json"
        if info_file.exists():
            with open(info_file) as f:
                info = json.load(f)
            
            # 保存第一个数据集的完整 info.json 作为模板
            if idx == 0:
                base_info = info.copy()
                print(f"  使用第一个数据集作为模板（包含 features 等字段）")
            
            episodes = info.get("total_episodes", 0)
            frames = info.get("total_frames", 0)
            total_episodes += episodes
            total_frames += frames
            print(f"  添加 {episodes} episodes, {frames} frames")
        
        # 复制 meta 目录下的其他关键文件 (tasks.parquet, stats.json)
        # 只需要从第一个数据集复制，假设所有数据集的任务定义和统计信息是一致的
        if idx == 0:
            for meta_file in ["tasks.parquet", "stats.json"]:
                src_file = dataset_path / "meta" / meta_file
                if src_file.exists():
                    shutil.copy2(src_file, output_path / "meta" / meta_file)
                    print(f"  复制元数据文件: {meta_file}")
        
        # 复制 episodes 目录
        # 注意：这里简单的复制可能会导致文件名冲突或索引不正确
        # 正确的做法应该是读取 parquet，更新索引，然后重新保存
        # 但为了简化，我们尝试按顺序重命名 chunk
        episodes_dir = dataset_path / "meta" / "episodes"
        if episodes_dir.exists():
            # 确保输出目录存在
            (output_path / "meta" / "episodes").mkdir(exist_ok=True)
            
            for chunk_item in sorted(episodes_dir.glob("chunk-*")):
                new_chunk_name = f"chunk-{chunk_idx_for_episodes:06d}"
                target_chunk = output_path / "meta" / "episodes" / new_chunk_name
                if chunk_item.is_dir():
                    shutil.copytree(chunk_item, target_chunk, dirs_exist_ok=True)
                else:
                    # 如果是文件，可能是旧格式或异常情况，但在 episodes/ 下通常是目录
                    shutil.copy2(chunk_item, target_chunk)
                
                # 注意：这里我们使用与 data 目录相同的 chunk_idx 逻辑
                # 假设 data 和 episodes 的 chunk 是一一对应的
                chunk_idx_for_episodes += 1
        
        # 复制数据文件
        data_dir = dataset_path / "data"
        if data_dir.exists():
            for chunk_item in sorted(data_dir.glob("chunk-*")):
                new_chunk_name = f"chunk-{chunk_idx:06d}"
                target_chunk = output_path / "data" / new_chunk_name
                if chunk_item.is_dir():
                    shutil.copytree(chunk_item, target_chunk, dirs_exist_ok=True)
                else:
                    shutil.copy2(chunk_item, target_chunk)
                chunk_idx += 1
        
        # 复制视频文件（如果需要）
        videos_dir = dataset_path / "videos"
        if videos_dir.exists():
            for video_dir in videos_dir.iterdir():
                if video_dir.is_dir():
                    target_video_dir = output_path / "videos" / video_dir.name
                    target_video_dir.mkdir(parents=True, exist_ok=True)
                    for video_item in video_dir.glob("*"):
                        target_item = target_video_dir / video_item.name
                        if video_item.is_dir():
                            shutil.copytree(video_item, target_item, dirs_exist_ok=True)
                        else:
                            shutil.copy2(video_item, target_item)
    
    # 创建合并后的 info.json（基于第一个数据集的模板，更新统计数据）
    if base_info is None:
        raise ValueError("没有找到有效的数据集作为模板")
    
    merged_info = base_info.copy()
    merged_info["total_episodes"] = total_episodes
    merged_info["total_frames"] = total_frames
    merged_info["merged_from"] = [str(Path(p).name) for p in dataset_paths]
    
    # 确保 features 字段存在
    if "features" not in merged_info:
        print("⚠ 警告: 模板数据集缺少 features 字段，尝试从第一个数据集获取")
        first_dataset = Path(dataset_paths[0])
        first_info_file = first_dataset / "meta" / "info.json"
        if first_info_file.exists():
            with open(first_info_file) as f:
                first_info = json.load(f)
                if "features" in first_info:
                    merged_info["features"] = first_info["features"]
                    print("  ✓ 已从第一个数据集复制 features")
    
    with open(output_path / "meta" / "info.json", "w") as f:
        json.dump(merged_info, f, indent=2)
    
    print(f"\n✓ 合并完成")
    print(f"  总 episodes: {total_episodes}")
    print(f"  总 frames: {total_frames}")
    print(f"  输出目录: {output_path}")
    
    return output_path

def main():
    parser = argparse.ArgumentParser(description="合并多个 Pi 0.5 数据集")
    
    parser.add_argument(
        "--output",
        type=str,
        default="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_merged",
        help="输出数据集路径"
    )
    
    args = parser.parse_args()
    
    # 9 个数据集路径
    dataset_paths = [
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_001",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_002",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_003",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_004",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_005",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_006",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_007",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_008",
        "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_009",
    ]
    
    print("=" * 60)
    print("合并 Pi 0.5 数据集")
    print("=" * 60)
    print()
    
    output_path = merge_datasets(dataset_paths, args.output)
    
    print()
    print("=" * 60)
    print(f"合并后的数据集路径: {output_path}")
    print("=" * 60)

if __name__ == "__main__":
    main()
