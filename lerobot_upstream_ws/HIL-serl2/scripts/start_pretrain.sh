#!/bin/bash
# LeRobot HIL-serl2 标准预训练：仅启动 Learner，用离线数据集训练，不接 Actor。
# 与官方流程一致：配置见 HIL-serl2/configs/train_config_hil_pretrain.json

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export PYTHONUNBUFFERED=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

echo "=========================================="
echo "HIL-serl2 预训练（标准 Learner 离线训练）"
echo "=========================================="
echo "配置: HIL-serl2/configs/train_config_hil_pretrain.json"
echo "输出: outputs/train/hil_pretrain"
echo "数据集: hil_all_rounds（约 6 万+ 条）"
echo "续训: 将配置中 resume 改为 true 后重新运行本脚本"
echo "=========================================="

python HIL-serl2/scripts/run_learner_pretrain.py
