#!/usr/bin/env python3
"""
Pi 0.5 LoRA 训练脚本（Python 版本）
提供更灵活的参数配置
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
            # 尝试使用 Python 模块方式
            try:
                import lerobot
                print("✓ lerobot 模块可用（可以使用 Python 方式调用）")
            except ImportError:
                print("✗ lerobot-train 命令和模块都不可用")
                return False
    except Exception as e:
        print(f"⚠ 检查 lerobot-train 时出错: {e}")
        # 不阻止训练，可能可以通过其他方式调用
        print("  继续检查其他依赖...")
    
    return True

def build_training_command(args):
    """构建训练命令"""
    cmd = ["lerobot-train"]
    
    # 数据集参数（repo_id 和 root 都需要）
    if args.dataset_root:
        cmd.append(f"--dataset.root={args.dataset_root}")
        # 即使使用 root，也需要提供一个 repo_id（可以是临时值）
        if args.dataset_repo_id:
            cmd.append(f"--dataset.repo_id={args.dataset_repo_id}")
        else:
            # 使用临时 repo_id
            cmd.append(f"--dataset.repo_id=local_dataset")
    elif args.dataset_repo_id:
        cmd.append(f"--dataset.repo_id={args.dataset_repo_id}")
    else:
        raise ValueError("必须提供 --dataset.repo_id 或 --dataset.root")
    
    cmd.extend([
        "--policy.type=pi05",
        f"--policy.pretrained_path={args.pretrained_path}",
        f"--policy.repo_id=local_pi05_lora",  # 必需参数，即使不推送到 hub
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
        "--dataset.video_backend=pyav",  # 使用 pyav 作为视频后端（避免 torchcodec 问题）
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
    
    # 梯度累积（移除，因为 lerobot-train 可能不支持）
    # if args.gradient_accumulation_steps > 1:
    #     cmd.append(f"--policy.gradient_accumulation_steps={args.gradient_accumulation_steps}")
    
    # Wandb 配置
    if args.wandb:
        cmd.append("--wandb.enable=true")
        if args.wandb_project:
            cmd.append(f"--wandb.project={args.wandb_project}")
    else:
        cmd.append("--wandb.enable=false")
    
    # 学习率（使用 optimizer.lr）
    if args.learning_rate:
        cmd.append(f"--optimizer.lr={args.learning_rate}")
    
    # 任务描述（移除，因为 lerobot-train 可能不支持此参数）
    # if hasattr(args, 'task_description') and args.task_description:
    #     cmd.append(f"--dataset.single_task={args.task_description}")
    
    return cmd

def main():
    parser = argparse.ArgumentParser(
        description="Pi 0.5 LoRA 训练脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 基本用法
  python train_pi05_lora.py --dataset.repo_id=lerobot/aloha_mobile_cabinet

  # 自定义配置
  python train_pi05_lora.py \\
      --dataset.repo_id=my_dataset \\
      --lora_rank=64 \\
      --batch_size=2 \\
      --steps=5000 \\
      --wandb
        """
    )
    
    # 数据集参数（repo_id 或 root）
    parser.add_argument(
        "--dataset.repo_id",
        dest="dataset_repo_id",
        type=str,
        required=False,
        help="Hugging Face 数据集仓库 ID"
    )
    parser.add_argument(
        "--dataset.root",
        dest="dataset_root",
        type=str,
        required=False,
        help="本地数据集路径"
    )
    
    # 输出配置
    parser.add_argument(
        "--output_dir",
        type=str,
        default="outputs/train/pi05_lora",
        help="模型输出目录 (默认: outputs/train/pi05_lora)"
    )
    parser.add_argument(
        "--job_name",
        type=str,
        default="pi05_lora_training",
        help="任务名称 (默认: pi05_lora_training)"
    )
    parser.add_argument(
        "--pretrained_path",
        type=str,
        default="lerobot/pi05_base",
        help="预训练模型路径 (默认: lerobot/pi05_base)"
    )
    
    # LoRA 配置
    parser.add_argument(
        "--lora_rank",
        type=int,
        default=128,
        help="LoRA rank (默认: 128)"
    )
    parser.add_argument(
        "--lora_alpha",
        type=int,
        default=256,
        help="LoRA alpha (默认: 256)"
    )
    parser.add_argument(
        "--lora_dropout",
        type=float,
        default=0.05,
        help="LoRA dropout (默认: 0.05)"
    )
    
    # 训练配置
    parser.add_argument(
        "--batch_size",
        type=int,
        default=1,
        help="批次大小 (默认: 1，建议 1-2 用于 16GB 显存)"
    )
    parser.add_argument(
        "--gradient_accumulation_steps",
        type=int,
        default=16,
        help="梯度累积步数 (默认: 16)"
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=3000,
        help="训练步数 (默认: 3000)"
    )
    parser.add_argument(
        "--learning_rate",
        type=float,
        default=None,
        help="学习率 (默认: 使用配置中的值)"
    )
    
    # 优化配置
    parser.add_argument(
        "--gradient_checkpointing",
        action="store_true",
        default=True,
        help="启用梯度检查点 (默认: True)"
    )
    parser.add_argument(
        "--dtype",
        type=str,
        choices=["bfloat16", "float32"],
        default="bfloat16",
        help="数据类型 (默认: bfloat16)"
    )
    parser.add_argument(
        "--device",
        type=str,
        choices=["cuda", "cpu"],
        default="cuda",
        help="设备类型 (默认: cuda)"
    )
    
    # 量化配置
    parser.add_argument(
        "--load_in_8bit",
        action="store_true",
        default=False,
        help="使用 8-bit 量化 (节省显存)"
    )
    parser.add_argument(
        "--load_in_4bit",
        action="store_true",
        default=False,
        help="使用 4-bit 量化 (更节省显存，推荐)"
    )
    parser.add_argument(
        "--bnb_4bit_compute_dtype",
        type=str,
        choices=["float16", "bfloat16"],
        default="float16",
        help="4-bit 量化的计算数据类型 (默认: float16)"
    )
    parser.add_argument(
        "--bnb_4bit_quant_type",
        type=str,
        choices=["nf4", "fp4"],
        default="nf4",
        help="4-bit 量化类型 (默认: nf4)"
    )
    parser.add_argument(
        "--bnb_4bit_use_double_quant",
        action="store_true",
        default=True,
        help="4-bit 量化使用双量化 (默认: True)"
    )
    
    # Wandb 配置
    parser.add_argument(
        "--wandb",
        action="store_true",
        default=False,
        help="启用 Wandb 日志"
    )
    parser.add_argument(
        "--task_description",
        type=str,
        default=None,
        help="任务描述（用于 Pi 0.5）"
    )
    parser.add_argument(
        "--wandb_project",
        type=str,
        default="lerobot-pi05-lora",
        help="Wandb 项目名称 (默认: lerobot-pi05-lora)"
    )
    
    # 其他选项
    parser.add_argument(
        "--dry_run",
        action="store_true",
        help="只显示命令，不执行"
    )
    parser.add_argument(
        "--check_only",
        action="store_true",
        help="只检查依赖，不执行训练"
    )
    
    args = parser.parse_args()
    
    # 如果只是检查，不需要数据集参数
    if args.check_only:
        print("=" * 60)
        print("检查依赖...")
        print("=" * 60)
        if not check_dependencies():
            sys.exit(1)
        print("\n✓ 所有依赖检查通过！")
        return
    
    # 检查依赖
    print("=" * 60)
    print("检查依赖...")
    print("=" * 60)
    if not check_dependencies():
        sys.exit(1)
    
    # 构建命令
    cmd = build_training_command(args)
    
    # 显示配置
    print("\n" + "=" * 60)
    print("训练配置")
    print("=" * 60)
    print(f"数据集: {args.dataset_repo_id}")
    print(f"输出目录: {args.output_dir}")
    print(f"任务名称: {args.job_name}")
    print(f"预训练模型: {args.pretrained_path}")
    print("")
    print("LoRA 配置:")
    print(f"  - Rank: {args.lora_rank}")
    print(f"  - Alpha: {args.lora_alpha}")
    print(f"  - Dropout: {args.lora_dropout}")
    print("")
    print("训练配置:")
    print(f"  - Batch Size: {args.batch_size}")
    print(f"  - Gradient Accumulation: {args.gradient_accumulation_steps}")
    print(f"  - Steps: {args.steps}")
    print(f"  - Gradient Checkpointing: {args.gradient_checkpointing}")
    print(f"  - Dtype: {args.dtype}")
    print(f"  - Device: {args.device}")
    print("=" * 60)
    print("")
    
    # 显示命令
    print("执行命令:")
    print(" ".join(cmd))
    print("")
    
    if args.dry_run:
        print("(dry-run 模式，未执行)")
        return
    
    # 直接执行训练（移除交互式输入，适合后台运行）
    # 执行训练
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n训练已取消")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"\n训练失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
