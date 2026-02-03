#!/bin/bash
# Pi 0.5 LoRA 训练脚本（智能版：自动处理目录冲突）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src:$PYTHONPATH"

OUTPUT_DIR="pi05/outputs/pi05_lora_multi_datasets"

echo "============================================================"
echo "Pi 0.5 LoRA 多数据集训练（智能版）"
echo "============================================================"
echo ""

# 智能处理输出目录
if [ -d "$OUTPUT_DIR" ]; then
    echo "检查输出目录: $OUTPUT_DIR"
    
    # 检查是否只有 logs 目录（训练失败留下的）
    if [ -d "$OUTPUT_DIR/logs" ] && [ $(ls -A "$OUTPUT_DIR" | grep -v logs | wc -l) -eq 0 ]; then
        echo "  目录只包含 logs，可能是之前失败的训练，清理中..."
        rm -rf "$OUTPUT_DIR"
        echo "  ✓ 已清理"
    elif [ -d "$OUTPUT_DIR/checkpoints" ]; then
        echo "  目录包含 checkpoints，可能是正在进行的训练"
        echo "  ⚠ 如果确定要重新开始，请手动删除目录或使用不同的输出目录"
        echo "  使用带时间戳的目录..."
        TIMESTAMP=$(date +%Y%m%d_%H%M%S)
        OUTPUT_DIR="${OUTPUT_DIR}_${TIMESTAMP}"
        echo "  新输出目录: $OUTPUT_DIR"
    else
        echo "  目录存在但内容未知，使用带时间戳的目录..."
        TIMESTAMP=$(date +%Y%m%d_%H%M%S)
        OUTPUT_DIR="${OUTPUT_DIR}_${TIMESTAMP}"
        echo "  新输出目录: $OUTPUT_DIR"
    fi
fi

echo ""
echo "使用输出目录: $OUTPUT_DIR"
echo ""

python3 /home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src/lerobot/scripts/lerobot_train.py \
    --dataset.repo_id="seeedstudio123/task pi0.5/my_dataset_merged" \
    --policy.type=pi05 \
    --policy.pretrained_path=pi05/base \
    --policy.repo_id=local_pi05_lora_multi \
    --output_dir="$OUTPUT_DIR" \
    --job_name=pi05_lora_multi \
    --peft.method_type=LORA \
    --peft.r=16 \
    --policy.gradient_checkpointing=true \
    --policy.dtype=bfloat16 \
    --policy.device=cuda \
    --batch_size=4 \
    --steps=20000 \
    --optimizer.lr=1e-4 \
    --scheduler.type=cosine_decay_with_warmup \
    --scheduler.peak_lr=1e-4 \
    --scheduler.decay_lr=1e-5 \
    --scheduler.num_warmup_steps=500 \
    --scheduler.num_decay_steps=20000 \
    --dataset.video_backend=pyav \
    --eval.n_episodes=50 \
    --eval.batch_size=5 \
    --save_freq=2000

