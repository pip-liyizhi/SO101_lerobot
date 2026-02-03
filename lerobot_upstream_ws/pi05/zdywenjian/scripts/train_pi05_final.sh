#!/bin/bash
# Pi 0.5 LoRA 训练脚本（最终版，只使用被识别的参数）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src:$PYTHONPATH"

# 使用带时间戳的唯一输出目录，避免目录已存在的问题
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="pi05/outputs/pi05_lora_multi_datasets_${TIMESTAMP}"

echo "============================================================"
echo "Pi 0.5 LoRA 多数据集训练（最终版）"
echo "============================================================"
echo ""
echo "输出目录: $OUTPUT_DIR"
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

