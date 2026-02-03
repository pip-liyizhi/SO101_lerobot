#!/bin/bash
# 用当前数据集对 HIL-serl2 预训练模型进行训练
# 使用 train_config_hilserl.json 中的 dataset 与 pretrained_path，仅启动 Learner（离线训练，不需要机械臂）

set -e
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 预训练 run 的 checkpoint 目录（配置里 pretrained_path 指向 checkpoints/last/pretrained_model）
CHECKPOINTS_DIR="/home/leaprobotics002/project/lerobot_upstream_ws/outputs/train/2026-01-26/17-16-30_hilserl_tomato_cup_9rounds/checkpoints"
LAST_LINK="${CHECKPOINTS_DIR}/last"

# 若没有 last 符号链接，则用当前最大步数 checkpoint 作为 last（便于 resume 与加载预训练）
if [ ! -e "$LAST_LINK" ]; then
  LATEST=$(ls -1d "${CHECKPOINTS_DIR}"/[0-9]* 2>/dev/null | sort -t/ -k2 -n | tail -1)
  if [ -n "$LATEST" ] && [ -d "$LATEST/pretrained_model" ]; then
    ln -sfn "$(basename "$LATEST")" "$LAST_LINK"
    echo "[OK] 已创建 last -> $(basename "$LATEST")，预训练路径将使用 checkpoints/last/pretrained_model"
  else
    echo "[WARN] 未找到可用 checkpoint，将使用配置中的 pretrained_path（若无则从头训练）"
  fi
fi

echo "=========================================="
echo "HIL-serl2：用当前数据集训练预训练模型"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "数据集:   seeedstudio123/hir_serl_9rounds_128（config 内 dataset.repo_id）"
echo "预训练:   checkpoints/last/pretrained_model（同上 run 的最新 checkpoint）"
echo "输出目录: config 内 output_dir（resume=true 时继续写入同目录）"
echo ""
echo "说明：仅启动 Learner，不需要机械臂与 Actor。"
echo "=========================================="
echo ""

python HIL-serl2/scripts/run_learner.py
