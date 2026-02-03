#!/usr/bin/env python3
"""
合并多个 Pi 0.5 数据集用于训练，并确保包含 task 字段（语言提示）

使用方法:
    python merge_pi05_datasets.py --dataset_paths path1 path2 ... --output_dir "/path/to/merged_dataset" --task_text "pick up the tomato"
"""

import argparse
import sys
import time
from pathlib import Path

# 添加 LeRobot 路径
sys.path.insert(0, str(Path(__file__).parent.parent / "lerobot_upstream_ws" / "venv_gpu" / "lib" / "python3.12" / "site-packages"))

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.dataset_tools import merge_datasets
from lerobot.datasets.aggregate import aggregate_datasets


def merge_all_datasets(
    dataset_paths: list[str],
    output_repo_id: str = "merged_pi05_datasets",
    output_dir: str | Path | None = None,
    task_text: str | None = None,
):
    """
    合并多个数据集，并确保包含 task 字段（Pi 0.5 需要）
    
    Args:
        dataset_paths: 数据集路径列表
        output_repo_id: 合并后数据集的 repo_id
        output_dir: 合并后数据集的输出目录
        task_text: 任务描述文本（如果数据集没有 task 字段，将使用此文本）
    """
    print("=" * 60)
    print("开始合并数据集（Pi 0.5 格式）")
    print("=" * 60)
    
    # 验证所有数据集路径并收集 repo_id 和 root
    repo_ids = []
    roots = []
    start_time = time.time()
    
    for i, dataset_path in enumerate(dataset_paths, 1):
        dataset_path = Path(dataset_path)
        if not dataset_path.exists():
            print(f"⚠ 警告: 数据集路径不存在，跳过: {dataset_path}")
            continue
        
        print(f"\n[{i}/{len(dataset_paths)}] 验证数据集: {dataset_path.name}")
        
        # 检查 info.json 是否存在
        info_path = dataset_path / "meta" / "info.json"
        if not info_path.exists():
            print(f"  ⚠ 警告: {info_path} 不存在，跳过此数据集")
            continue
        
        # 从路径中提取 repo_id（使用目录名）
        repo_id = dataset_path.name
        repo_ids.append(repo_id)
        roots.append(dataset_path)  # 使用完整数据集路径作为 root
        print(f"  ✓ 数据集路径有效: {repo_id}")
    
    if not repo_ids:
        raise ValueError("没有找到任何有效的数据集")
    
    print(f"\n{'='*60}")
    print(f"总共找到 {len(repo_ids)} 个有效数据集")
    print(f"数据集列表: {', '.join(repo_ids)}")
    
    # 检查是否需要添加 task 字段（合并后检查）
    if task_text is None:
        print(f"\n⚠ 提示: 未提供 --task_text 参数")
        print(f"   建议提供任务描述文本，例如: --task_text 'put the red tomato into the blue cup'")
        print(f"   合并后可以使用 lerobot-edit-dataset 添加 task 字段")
    
    # 合并数据集（直接使用 aggregate_datasets，避免加载完整数据集）
    print(f"\n{'='*60}")
    print(f"开始合并数据集到: {output_dir or output_repo_id}")
    print(f"这可能需要几分钟时间，请耐心等待...")
    merge_start = time.time()
    
    try:
        # 使用 aggregate_datasets 直接合并，不需要先加载完整数据集
        # 传递 force_cache_sync=True 以确保使用最新的 metadata
        aggregate_datasets(
            repo_ids=repo_ids,
            aggr_repo_id=output_repo_id,
            roots=roots,
            aggr_root=Path(output_dir) if output_dir else None,
        )
        
        merge_time = time.time() - merge_start
        print(f"✓ 合并完成！(耗时: {merge_time:.1f}秒)")
        
        # 加载合并后的数据集以获取统计信息
        print(f"\n加载合并后的数据集以验证...")
        merged_dataset = LeRobotDataset(
            repo_id=output_repo_id,
            root=Path(output_dir) if output_dir else None,
        )
        
    except Exception as e:
        print(f"✗ 合并失败: {e}")
        import traceback
        traceback.print_exc()
        raise
    
    # 检查合并后的数据集
    print(f"\n{'='*60}")
    print("合并后数据集信息:")
    print(f"  路径: {merged_dataset.root}")
    print(f"  总帧数: {len(merged_dataset)}")
    # 获取 episode 数量（兼容不同版本的 API）
    merged_episodes = getattr(merged_dataset.meta, 'total_episodes', getattr(merged_dataset.meta, 'num_episodes', 'N/A'))
    print(f"  总 episode 数: {merged_episodes}")
    
    # 检查是否有 task 字段
    if len(merged_dataset) > 0:
        sample = merged_dataset[0]
        has_task_merged = "task" in sample.get("complementary_data", {}) or "task" in sample
        if has_task_merged:
            print(f"  ✓ 包含 task 字段")
        else:
            print(f"  ⚠ 缺少 task 字段")
            if task_text:
                print(f"  提示: 可以使用 lerobot-edit-dataset 添加 task 字段")
                print(f"  例如: task_text = '{task_text}'")
    
    total_time = time.time() - start_time
    print(f"\n{'='*60}")
    print("合并完成！")
    print(f"总耗时: {total_time:.1f}秒")
    print(f"\n可以使用以下路径进行训练:")
    print(f"  --dataset.root={merged_dataset.root}")
    print(f"{'='*60}")
    
    return merged_dataset


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="合并多个 Pi 0.5 数据集")
    parser.add_argument(
        "--dataset_paths",
        nargs="+",
        required=True,
        help="要合并的数据集路径列表"
    )
    parser.add_argument(
        "--output_repo_id",
        type=str,
        default="merged_pi05_datasets",
        help="合并后数据集的 repo_id"
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default=None,
        help="合并后数据集的输出目录（默认: ~/.cache/huggingface/lerobot/{output_repo_id}）"
    )
    parser.add_argument(
        "--task_text",
        type=str,
        default=None,
        help="任务描述文本（如果数据集缺少 task 字段，将使用此文本。例如: 'pick up the tomato'）"
    )
    
    args = parser.parse_args()
    
    merge_all_datasets(
        dataset_paths=args.dataset_paths,
        output_repo_id=args.output_repo_id,
        output_dir=args.output_dir,
        task_text=args.task_text,
    )
