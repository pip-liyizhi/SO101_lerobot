#!/bin/bash
# Pi 0.5 LoRA 多数据集训练脚本（Shell 版本）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 训练参数
PRETRAINED_PATH="pi05/base"
OUTPUT_DIR="pi05/outputs/pi05_lora_multi_datasets"
JOB_NAME="pi05_lora_multi"

# LoRA 配置 - 使用新的参数
LORA_RANK=16          # 增加 rank，提高模型容量（之前是 8）
LORA_ALPHA=32         # 增加 alpha，提高 LoRA 影响（之前是 16）
LORA_DROPOUT=0.05

# 训练配置 - 使用新的参数
BATCH_SIZE=4          # 增加 batch size（之前可能是 2）
STEPS=20000           # 增加训练步数（多训练一些轮次）
OPTIMIZER_LR=1e-4     # 使用更高的学习率
SCHEDULER_WARMUP_STEPS=500  # 增加 warmup 步数

# 数据集 - 使用合并后的数据集
# 如果需要合并数据集，先运行: python3 my_scripts/merge_pi05_datasets_for_training.py
DATASET_REPO_ID="seeedstudio123/task pi0.5/my_dataset_merged"

echo "============================================================"
echo "Pi 0.5 LoRA 多数据集训练"
echo "============================================================"
echo ""
echo "配置:"
echo "  预训练模型: $PRETRAINED_PATH"
echo "  输出目录: $OUTPUT_DIR"
echo "  任务名称: $JOB_NAME"
echo "  LoRA rank: $LORA_RANK"
echo "  LoRA alpha: $LORA_ALPHA"
echo "  批次大小: $BATCH_SIZE"
echo "  训练步数: $STEPS"
echo "  学习率: $OPTIMIZER_LR"
echo "  数据集: $DATASET_REPO_ID"
echo ""

# 执行训练（设置 PYTHONPATH 使用已安装的包）
export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/venv_gpu/lib/python3.12/site-packages:$PYTHONPATH"
python3 -c "
import sys
sys.path.insert(0, '/home/leaprobotics002/project/lerobot_upstream_ws/venv_gpu/lib/python3.12/site-packages')
from lerobot.configs import parser
import subprocess

# 构建训练命令
cmd = [
    'python3', '-m', 'lerobot.rl.learner',
] + sys.argv[1:]
subprocess.run(cmd)
" \
    --dataset.repo_id="$DATASET_REPO_ID" \
    --policy.type=pi05 \
    --policy.pretrained_path="$PRETRAINED_PATH" \
    --policy.repo_id=local_pi05_lora_multi \
    --output_dir="$OUTPUT_DIR" \
    --job_name="$JOB_NAME" \
    --policy.lora_rank=$LORA_RANK \
    --policy.lora_alpha=$LORA_ALPHA \
    --policy.lora_dropout=$LORA_DROPOUT \
    --policy.gradient_checkpointing=true \
    --policy.dtype=bfloat16 \
    --policy.device=cuda \
    --batch_size=$BATCH_SIZE \
    --steps=$STEPS \
    --optimizer_lr=$OPTIMIZER_LR \
    --scheduler_warmup_steps=$SCHEDULER_WARMUP_STEPS \
    --scheduler_decay_steps=$STEPS \
    --save_every=2000 \
    --eval_every=2000 \
    --policy.load_in_4bit=true \
    --policy.bnb_4bit_compute_dtype=bfloat16 \
    --policy.bnb_4bit_quant_type=nf4 \
    --policy.bnb_4bit_use_double_quant=true \
    --dataset.video_backend=pyav \
    --eval_every=1000 \
    --save_every=1000 \
    --log_every=100

echo ""
echo "============================================================"
echo "训练完成"
echo "============================================================"
