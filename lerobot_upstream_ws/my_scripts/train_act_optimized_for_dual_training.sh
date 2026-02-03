#!/bin/bash
# ACT 训练脚本（极致资源优化版本，以HIL-SERL为主项目）
# 优先保证HIL-SERL资源需求，ACT训练采用最小资源占用配置

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 资源分配策略：以HIL-SERL为主
# HIL-SERL需求：~24 GB RAM, ~1.0 GB GPU显存（主项目，优先保证）
# ACT训练可用：~4 GB RAM, ~14 GB GPU显存（辅助项目，最小化占用）

# 极致优化参数说明：
# - batch_size: 8 → 2 (减少75%的batch数据内存和GPU显存)
# - num_workers: 4 → 0 (主进程加载数据，无额外worker进程，内存占用最小)
# 预计内存占用：~3-4 GB（原~10 GB，减少60-70%）
# 预计GPU显存：~4-5 GB（原~7 GB，减少30-40%）

RUN_ID=$(date +%Y%m%d_%H%M%S)
OUT_DIR=outputs/train/act_straighten_cup_11rounds_80k_${RUN_ID}
LOG_DIR=outputs/train_logs
mkdir -p "$LOG_DIR"

echo "=========================================="
echo "ACT 训练（极致资源优化版本）"
echo "=========================================="
echo "优化策略：以HIL-SERL为主项目，ACT训练最小化资源占用"
echo ""
echo "资源分配："
echo "  HIL-SERL（主项目）：~24 GB RAM, ~1.0 GB GPU"
echo "  ACT训练（辅助项目）：~3-4 GB RAM, ~4-5 GB GPU"
echo "  系统预留：~4 GB RAM, ~1.0 GB GPU"
echo ""
echo "优化参数："
echo "  - batch_size: 2 (原8，减少75%)"
echo "  - num_workers: 0 (原4，主进程加载，无额外worker)"
echo ""
echo "预计资源占用："
echo "  - RAM: ~3-4 GB (原~10 GB，减少60-70%)"
echo "  - GPU显存: ~4-5 GB (原~7 GB，减少30-40%)"
echo ""
echo "⚠️  注意：训练速度可能较慢（数据加载在主进程）"
echo "=========================================="
echo ""

HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --dataset.repo_id=seeedstudio123/task_Straighten_the_blue_cup_11rounds_clean \
  --dataset.video_backend=pyav \
  --policy.type=act \
  --policy.device=cuda \
  --policy.push_to_hub=false \
  --batch_size=2 \
  --num_workers=0 \
  --steps=80000 \
  --job_name=act_straighten_cup_11rounds_80k_minimal \
  --output_dir="$OUT_DIR" \
  2>&1 | tee "$LOG_DIR/act_straighten_cup_11rounds_80k_minimal_${RUN_ID}.log"
