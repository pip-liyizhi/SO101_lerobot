#!/bin/bash
# Pi 0.5 LoRA 训练脚本
# 使用方法: ./train_pi05_lora.sh <dataset_repo_id> [output_dir] [job_name]

set -e

# 激活虚拟环境
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/lerobot_upstream_ws/venv_gpu"

if [ ! -d "$VENV_PATH" ]; then
    echo "错误: 虚拟环境不存在: $VENV_PATH"
    exit 1
fi

source "$VENV_PATH/bin/activate"

# 检查参数
if [ -z "$1" ]; then
    echo "使用方法: $0 <dataset_repo_id> [output_dir] [job_name]"
    echo ""
    echo "示例:"
    echo "  $0 lerobot/aloha_mobile_cabinet"
    echo "  $0 my_dataset outputs/train/pi05_lora my_pi05_lora_training"
    exit 1
fi

DATASET_REPO_ID="$1"
OUTPUT_DIR="${2:-outputs/train/pi05_lora}"
JOB_NAME="${3:-pi05_lora_training}"

# 检查 PEFT
python -c "from peft import LoraConfig; print('✓ PEFT 库可用')" || {
    echo "错误: PEFT 库未安装，请运行: pip install peft"
    exit 1
}

# 检查 GPU
if command -v nvidia-smi &> /dev/null; then
    echo "=== GPU 信息 ==="
    nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader
    echo ""
fi

echo "============================================================"
echo "Pi 0.5 LoRA 训练配置"
echo "============================================================"
echo "数据集: $DATASET_REPO_ID"
echo "输出目录: $OUTPUT_DIR"
echo "任务名称: $JOB_NAME"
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
    --dataset.repo_id="$DATASET_REPO_ID"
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
    --wandb.enable=false
)

echo "执行命令:"
echo "${CMD[@]}"
echo ""
read -p "按 Enter 继续，或 Ctrl+C 取消..."

# 执行训练
"${CMD[@]}"
