#!/bin/bash
# Pi 0.5 LoRA 训练脚本（智能版 V2：修复数据集和路径问题）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src:$PYTHONPATH"
export HF_HUB_OFFLINE=1
export LEROBOT_OFFLINE=1

# 使用新的数据集路径（无空格）
DATASET_REPO_ID="seeedstudio123/pi05_merged_dataset"
DATASET_ROOT="/home/leaprobotics002/project/lerobot_upstream_ws/pi05/data/merged_dataset"

OUTPUT_DIR="pi05/outputs/pi05_lora_multi_datasets"

echo "============================================================"
echo "Pi 0.5 LoRA 多数据集训练（智能版 V2）"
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
echo "使用数据集路径: $DATASET_ROOT"
echo ""

# 注意：
# --dataset.repo_id 必须是符合 HF 规范的 ID (user/repo)，即使是本地数据
# --dataset.root 指定本地数据路径，这样 lerobot 就不会去 Hub 下载
# 确保 dataset.root 指向包含 meta/ 和 data/ 的目录

python3 -c "import sys; sys.path.append('/home/leaprobotics002/project/lerobot_upstream_ws/pi05/zdywenjian/scripts'); import patch_openpi_transformers; import patch_lerobot_offline; from lerobot.scripts.lerobot_train import main; main()" \
    --dataset.repo_id="$DATASET_REPO_ID" \
    --dataset.root="$DATASET_ROOT" \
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
    --batch_size=2 \
    --num_workers=0 \
    --steps=20000 \
    --optimizer.lr=1e-4 \
    --scheduler.type=cosine_decay_with_warmup \
    --scheduler.peak_lr=1e-4 \
    --scheduler.decay_lr=1e-5 \
    --scheduler.num_warmup_steps=500 \
    --scheduler.num_decay_steps=20000 \
    --dataset.video_backend=pyav \
    --eval.n_episodes=50 \
    --eval.batch_size=2 \
    --save_freq=2000

