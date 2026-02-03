#!/usr/bin/env python3
"""
合并多个 Pi 0.5 数据集用于训练 (V2: 修复 episodes schema 和索引)
"""

import argparse
from pathlib import Path
import json
import shutil
import pandas as pd
import numpy as np

def merge_datasets(dataset_paths, output_path):
    """合并多个数据集，并修复 episodes 索引和 schema"""
    output_path = Path(output_path)
    if output_path.exists():
        shutil.rmtree(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # 创建输出目录结构
    (output_path / "data").mkdir(exist_ok=True)
    (output_path / "meta").mkdir(exist_ok=True)
    (output_path / "meta" / "episodes").mkdir(exist_ok=True)
    (output_path / "videos").mkdir(exist_ok=True)
    
    total_episodes = 0
    total_frames = 0
    chunk_idx = 0
    chunk_idx_for_episodes = 0
    base_info = None
    
    # 全局帧索引计数器，用于计算 dataset_from_index / dataset_to_index
    global_frame_offset = 0
    global_episode_offset = 0
    
    # 合并所有数据集
    for idx, dataset_path in enumerate(dataset_paths):
        dataset_path = Path(dataset_path)
        if not dataset_path.exists():
            print(f"⚠ 跳过不存在的数据集: {dataset_path}")
            continue
        
        print(f"处理数据集: {dataset_path.name}")
        
        # 1. 处理 info.json 和元数据
        info_file = dataset_path / "meta" / "info.json"
        if info_file.exists():
            with open(info_file) as f:
                info = json.load(f)
            
            if idx == 0:
                base_info = info.copy()
                print(f"  使用第一个数据集作为模板")
                # 复制 stats.json 和 tasks.parquet
                for meta_file in ["tasks.parquet", "stats.json"]:
                    src_file = dataset_path / "meta" / meta_file
                    if src_file.exists():
                        shutil.copy2(src_file, output_path / "meta" / meta_file)
            
            episodes_count = info.get("total_episodes", 0)
            frames_count = info.get("total_frames", 0)
            total_episodes += episodes_count
            total_frames += frames_count
            print(f"  添加 {episodes_count} episodes, {frames_count} frames")

        # 2. 处理 episodes parquet 文件 (关键修复)
        episodes_dir = dataset_path / "meta" / "episodes"
        if episodes_dir.exists():
            for chunk_item in sorted(episodes_dir.glob("chunk-*")):
                # 遍历 chunk 内的 parquet 文件
                for pq_file in sorted(chunk_item.glob("*.parquet")):
                    try:
                        df = pd.read_parquet(pq_file)
                        
                        # 0. 统一 Schema：移除 stats/ 开头的列
                        cols_to_drop = [c for c in df.columns if c.startswith("stats/")]
                        if cols_to_drop:
                            df.drop(columns=cols_to_drop, inplace=True)
                        
                        # 1. 补全缺失的关键列 (length, tasks)
                        if 'length' not in df.columns:
                            if 'dataset_to_index' in df.columns and 'dataset_from_index' in df.columns:
                                df['length'] = df['dataset_to_index'] - df['dataset_from_index']
                                print(f"  ℹ 补全 {pq_file.name} 的 length 列")
                            else:
                                print(f"  ⚠ 错误: {pq_file.name} 缺少 length 且无法计算")
                                continue # 跳过此文件

                        if 'tasks' not in df.columns:
                            # 假设所有任务都是 "Grab the black cube"，或者从 tasks.parquet 获取
                            # 为了简单，我们使用一个默认列表
                            # 注意：pandas 存储 list column 需要特殊处理，或者是 object dtype
                            task_val = ["Grab the black cube"]
                            df['tasks'] = [task_val for _ in range(len(df))]
                            print(f"  ℹ 补全 {pq_file.name} 的 tasks 列")

                        # 2. 修复索引
                        df['episode_index'] = df['episode_index'] + global_episode_offset
                        
                        # 3. 重新计算/更新 dataset_from_index 和 dataset_to_index
                        # 基于 length 重新计算，确保连续性
                        lengths = df['length'].values
                        starts = np.zeros_like(lengths)
                        ends = np.zeros_like(lengths)
                        
                        current_offset = global_frame_offset
                        for i, length in enumerate(lengths):
                            starts[i] = current_offset
                            ends[i] = current_offset + length
                            current_offset += length
                        
                        df['dataset_from_index'] = starts
                        df['dataset_to_index'] = ends
                        
                        # 更新全局帧偏移量
                        global_frame_offset = current_offset 
                        
                        # 保存到新路径
                        new_chunk_name = f"chunk-{chunk_idx_for_episodes:06d}"
                        new_chunk_dir = output_path / "meta" / "episodes" / new_chunk_name
                        new_chunk_dir.mkdir(exist_ok=True)
                        
                        # 保持文件名一致 (file-000.parquet)
                        target_file = new_chunk_dir / pq_file.name
                        df.to_parquet(target_file)
                        
                        chunk_idx_for_episodes += 1
                        
                    except Exception as e:
                        print(f"  ❌ 处理 {pq_file} 失败: {e}")

            # 更新全局 episode 偏移量
            global_episode_offset += episodes_count

        # 3. 复制数据文件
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
        
        # 4. 复制视频文件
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
    
    # 创建合并后的 info.json
    if base_info:
        merged_info = base_info.copy()
        merged_info["total_episodes"] = total_episodes
        merged_info["total_frames"] = total_frames
        merged_info["merged_from"] = [str(Path(p).name) for p in dataset_paths]
        
        if "features" not in merged_info:
             # 再次尝试从第一个数据集获取 features
             first_dataset = Path(dataset_paths[0])
             first_info_file = first_dataset / "meta" / "info.json"
             if first_info_file.exists():
                 with open(first_info_file) as f:
                     first_info = json.load(f)
                     if "features" in first_info:
                         merged_info["features"] = first_info["features"]

        with open(output_path / "meta" / "info.json", "w") as f:
            json.dump(merged_info, f, indent=2)
    
    print(f"\n✓ 合并完成")
    print(f"  总 episodes: {total_episodes}")
    print(f"  总 frames: {total_frames} (计算值: {global_frame_offset})")
    print(f"  输出目录: {output_path}")
    
    return output_path

def main():
    parser = argparse.ArgumentParser(description="合并多个 Pi 0.5 数据集 (V2)")
    parser.add_argument("--output", type=str, required=True, help="输出数据集路径")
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
    
    merge_datasets(dataset_paths, args.output)

if __name__ == "__main__":
    main()
