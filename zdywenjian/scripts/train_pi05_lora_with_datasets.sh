#!/bin/bash
# 使用修复后的数据集训练 Pi 0.5 LoRA
# 任务: "将红色的小番茄放到旁边的蓝色杯子中"

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/lerobot_upstream_ws/venv_gpu"

if [ ! -d "$VENV_PATH" ]; then
    echo "错误: 虚拟环境不存在: $VENV_PATH"
    exit 1
fi

source "$VENV_PATH/bin/activate"

# 数据集路径（可以指定单个或多个）
DATASET_BASE="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5"

# 默认使用第一个数据集，或可以通过参数指定
if [ -z "$1" ]; then
    DATASET_PATH="$DATASET_BASE/my_dataset_round_001"
    echo "使用默认数据集: my_dataset_round_001"
else
    DATASET_PATH="$DATASET_BASE/$1"
    echo "使用指定数据集: $1"
fi

if [ ! -d "$DATASET_PATH" ]; then
    echo "错误: 数据集不存在: $DATASET_PATH"
    exit 1
fi

OUTPUT_DIR="${2:-outputs/train/pi05_lora_tomato_task}"
JOB_NAME="${3:-pi05_lora_tomato_task}"

echo "============================================================"
echo "Pi 0.5 LoRA 训练 - 番茄任务"
echo "============================================================"
echo "数据集: $DATASET_PATH"
echo "输出目录: $OUTPUT_DIR"
echo "任务名称: $JOB_NAME"
echo "任务描述: 将红色的小番茄放到旁边的蓝色杯子中"
echo ""
echo "LoRA 配置:"
echo "  - LoRA Rank: 128"
echo "  - LoRA Alpha: 256"
echo "  - LoRA Dropout: 0.05"
echo ""
echo "优化配置:"
echo "  - Gradient Checkpointing: true"
echo "  - Dtype: bfloat16"
echo "  - Batch Size: 1"
echo "  - Gradient Accumulation: 16"
echo "============================================================"
echo ""

# 构建训练命令
CMD=(
    lerobot-train
    --dataset.root="$DATASET_PATH"
    --policy.type=pi05
    --policy.pretrained_path=lerobot/pi05_base
    --output_dir="$OUTPUT_DIR"
    --job_name="$JOB_NAME"
    --policy.lora_rank=128
    --policy.lora_alpha=256
    --policy.lora_dropout=0.05
    --policy.gradient_checkpointing=true
    --policy.dtype=bfloat16
    --policy.device=cuda
    --batch_size=1
    --gradient_accumulation_steps=16
    --steps=3000
    --policy.scheduler_decay_steps=3000
    --dataset.single_task="将红色的小番茄放到旁边的蓝色杯子中"
    --wandb.enable=false
)

echo "执行命令:"
echo "${CMD[@]}"
echo ""
read -p "按 Enter 继续，或 Ctrl+C 取消..."

# 执行训练
"${CMD[@]}"
