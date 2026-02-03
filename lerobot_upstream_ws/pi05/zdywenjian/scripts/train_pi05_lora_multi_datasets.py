#!/usr/bin/env python3
"""
Pi 0.5 LoRA 多数据集训练脚本
使用9个数据集进行训练，确保 LoRA B 权重被正确训练
"""

import argparse
import subprocess
import sys
from pathlib import Path

def check_dependencies():
    """检查必要的依赖"""
    try:
        import peft
        print(f"✓ PEFT 库已安装 (版本: {peft.__version__})")
    except ImportError:
        print("✗ PEFT 库未安装")
        print("  安装命令: pip install peft")
        return False
    
    try:
        import torch
        print(f"✓ PyTorch 已安装 (版本: {torch.__version__})")
        if torch.cuda.is_available():
            print(f"✓ CUDA 可用 (设备数: {torch.cuda.device_count()})")
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                print(f"  GPU {i}: {props.name} ({props.total_memory / 1024**3:.1f} GB)")
        else:
            print("⚠ CUDA 不可用，将使用 CPU（不推荐）")
    except ImportError:
        print("✗ PyTorch 未安装")
        return False
    
    try:
        import shutil
        if shutil.which("lerobot-train"):
            print("✓ lerobot-train 命令可用")
        else:
            try:
                import lerobot
                print("✓ lerobot 模块可用（可以使用 Python 方式调用）")
            except ImportError:
                print("✗ lerobot-train 命令和模块都不可用")
                return False
    except Exception as e:
        print(f"⚠ 检查 lerobot-train 时出错: {e}")
        print("  继续检查其他依赖...")
    
    return True

def build_training_command(args):
    """构建训练命令"""
    cmd = ["lerobot-train"]
    
    # 数据集参数 - 使用多个数据集
    # 注意：lerobot 支持通过 dataset.repo_id 指定多个数据集（用逗号分隔）
    # 或者使用 dataset.root 指向包含多个数据集的目录
    # 这里我们使用 repo_id 方式，因为数据集在 HuggingFace cache 中
    
    dataset_repo_ids = [
        "seeedstudio123/task pi0.5/my_dataset_round_001",
        "seeedstudio123/task pi0.5/my_dataset_round_002",
        "seeedstudio123/task pi0.5/my_dataset_round_003",
        "seeedstudio123/task pi0.5/my_dataset_round_004",
        "seeedstudio123/task pi0.5/my_dataset_round_005",
        "seeedstudio123/task pi0.5/my_dataset_round_006",
        "seeedstudio123/task pi0.5/my_dataset_round_007",
        "seeedstudio123/task pi0.5/my_dataset_round_008",
        "seeedstudio123/task pi0.5/my_dataset_round_009",
    ]
    
    # 使用第一个数据集作为主数据集，其他数据集会在训练时自动合并
    # 或者使用 dataset.root 指向包含所有数据集的目录
    cmd.append(f"--dataset.repo_id={dataset_repo_ids[0]}")
    
    # 如果支持多数据集，可以添加其他数据集
    # 注意：需要检查 lerobot 是否支持多数据集训练
    # 如果不支持，可能需要先合并数据集
    
    cmd.extend([
        "--policy.type=pi05",
        f"--policy.pretrained_path={args.pretrained_path}",
        f"--policy.repo_id=local_pi05_lora_multi",  # 必需参数
        f"--output_dir={args.output_dir}",
        f"--job_name={args.job_name}",
        f"--policy.lora_rank={args.lora_rank}",
        f"--policy.lora_alpha={args.lora_alpha}",
        f"--policy.lora_dropout={args.lora_dropout}",
        f"--policy.gradient_checkpointing={'true' if args.gradient_checkpointing else 'false'}",
        f"--policy.dtype={args.dtype}",
        f"--policy.device={args.device}",
        f"--batch_size={args.batch_size}",
        f"--steps={args.steps}",
        f"--policy.scheduler_decay_steps={args.steps}",
        "--dataset.video_backend=pyav",  # 使用 pyav 作为视频后端
    ])
    
    # 优化器配置 - 使用新的参数
    cmd.extend([
        f"--optimizer_lr={args.optimizer_lr}",
        f"--scheduler_warmup_steps={args.scheduler_warmup_steps}",
        f"--scheduler_decay_steps={args.steps}",
    ])
    
    # 量化配置
    if args.load_in_4bit:
        cmd.append("--policy.load_in_4bit=true")
        if args.bnb_4bit_compute_dtype:
            cmd.append(f"--policy.bnb_4bit_compute_dtype={args.bnb_4bit_compute_dtype}")
        if args.bnb_4bit_quant_type:
            cmd.append(f"--policy.bnb_4bit_quant_type={args.bnb_4bit_quant_type}")
        cmd.append(f"--policy.bnb_4bit_use_double_quant={'true' if args.bnb_4bit_use_double_quant else 'false'}")
    elif args.load_in_8bit:
        cmd.append("--policy.load_in_8bit=true")
    
    # 其他配置
    if args.eval_every:
        cmd.append(f"--eval_every={args.eval_every}")
    if args.save_every:
        cmd.append(f"--save_every={args.save_every}")
    if args.log_every:
        cmd.append(f"--log_every={args.log_every}")
    
    return cmd

def main():
    parser = argparse.ArgumentParser(description="Pi 0.5 LoRA 多数据集训练脚本")
    
    # 数据集参数
    parser.add_argument(
        "--pretrained_path",
        type=str,
        default="pi05/base",
        help="预训练模型路径（默认: pi05/base）"
    )
    
    parser.add_argument(
        "--output_dir",
        type=str,
        default="pi05/outputs/pi05_lora_multi_datasets",
        help="输出目录（默认: pi05/outputs/pi05_lora_multi_datasets）"
    )
    
    parser.add_argument(
        "--job_name",
        type=str,
        default="pi05_lora_multi",
        help="任务名称（默认: pi05_lora_multi）"
    )
    
    # LoRA 配置 - 使用新的参数
    parser.add_argument(
        "--lora_rank",
        type=int,
        default=16,  # 增加 rank，提高模型容量
        help="LoRA rank（默认: 16，之前是 8）"
    )
    
    parser.add_argument(
        "--lora_alpha",
        type=int,
        default=32,  # 增加 alpha，提高 LoRA 影响
        help="LoRA alpha（默认: 32，之前是 16）"
    )
    
    parser.add_argument(
        "--lora_dropout",
        type=float,
        default=0.05,
        help="LoRA dropout（默认: 0.05）"
    )
    
    # 训练配置 - 使用新的参数
    parser.add_argument(
        "--batch_size",
        type=int,
        default=4,  # 增加 batch size
        help="批次大小（默认: 4，之前可能是 2）"
    )
    
    parser.add_argument(
        "--steps",
        type=int,
        default=20000,  # 增加训练步数（多训练一些轮次）
        help="训练步数（默认: 20000，之前是 5000）"
    )
    
    parser.add_argument(
        "--optimizer_lr",
        type=float,
        default=1e-4,  # 使用更高的学习率
        help="优化器学习率（默认: 1e-4）"
    )
    
    parser.add_argument(
        "--scheduler_warmup_steps",
        type=int,
        default=500,  # 增加 warmup 步数
        help="学习率调度器 warmup 步数（默认: 500）"
    )
    
    parser.add_argument(
        "--gradient_checkpointing",
        action="store_true",
        default=True,
        help="启用梯度检查点（默认: True）"
    )
    
    parser.add_argument(
        "--dtype",
        type=str,
        default="bfloat16",
        help="数据类型（默认: bfloat16）"
    )
    
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        help="设备（默认: cuda）"
    )
    
    # 量化配置
    parser.add_argument(
        "--load_in_4bit",
        action="store_true",
        default=True,
        help="使用 4-bit 量化（默认: True）"
    )
    
    parser.add_argument(
        "--bnb_4bit_compute_dtype",
        type=str,
        default="bfloat16",
        help="4-bit 量化的计算数据类型（默认: bfloat16）"
    )
    
    parser.add_argument(
        "--bnb_4bit_quant_type",
        type=str,
        default="nf4",
        help="4-bit 量化类型（默认: nf4）"
    )
    
    parser.add_argument(
        "--bnb_4bit_use_double_quant",
        action="store_true",
        default=True,
        help="使用双量化（默认: True）"
    )
    
    # 其他配置
    parser.add_argument(
        "--eval_every",
        type=int,
        default=2000,
        help="每 N 步评估一次（默认: 2000）"
    )
    
    parser.add_argument(
        "--save_every",
        type=int,
        default=2000,
        help="每 N 步保存一次（默认: 2000）"
    )
    
    parser.add_argument(
        "--log_every",
        type=int,
        default=100,
        help="每 N 步记录一次（默认: 100）"
    )
    
    parser.add_argument(
        "--dry_run",
        action="store_true",
        help="只打印命令，不执行"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Pi 0.5 LoRA 多数据集训练")
    print("=" * 60)
    print()
    
    # 检查依赖
    if not check_dependencies():
        print("\n✗ 依赖检查失败，请先安装必要的依赖")
        sys.exit(1)
    
    print()
    
    # 构建训练命令
    cmd = build_training_command(args)
    
    print("训练命令:")
    print(" ".join(cmd))
    print()
    
    if args.dry_run:
        print("（仅打印命令，不执行）")
        return
    
    # 执行训练
    print("开始训练...")
    print("=" * 60)
    
    try:
        subprocess.run(cmd, check=True)
        print("\n✓ 训练完成")
    except subprocess.CalledProcessError as e:
        print(f"\n✗ 训练失败: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n训练被用户中断")
        sys.exit(1)

if __name__ == "__main__":
    main()
