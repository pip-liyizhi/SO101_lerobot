#!/bin/bash
# Pi 0.5 LoRA 训练脚本（修复版，使用正确的 PEFT 参数）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src:$PYTHONPATH"

echo "============================================================"
echo "Pi 0.5 LoRA 多数据集训练（修复版）"
echo "============================================================"
echo ""

python3 /home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src/lerobot/scripts/lerobot_train.py \
    --dataset.repo_id="seeedstudio123/task pi0.5/my_dataset_merged" \
    --policy.type=pi05 \
    --policy.pretrained_path=pi05/base \
    --policy.repo_id=local_pi05_lora_multi \
    --output_dir=pi05/outputs/pi05_lora_multi_datasets \
    --job_name=pi05_lora_multi \
    --peft.method=LORA \
    --peft.r=16 \
    --peft.lora_alpha=32 \
    --peft.lora_dropout=0.05 \
    --policy.gradient_checkpointing=true \
    --policy.dtype=bfloat16 \
    --policy.device=cuda \
    --batch_size=4 \
    --steps=20000 \
    --optimizer.lr=1e-4 \
    --scheduler.num_warmup_steps=500 \
    --scheduler.num_decay_steps=20000 \
    --dataset.video_backend=pyav \
    --eval.n_episodes=5 \
    --save_freq=2000

