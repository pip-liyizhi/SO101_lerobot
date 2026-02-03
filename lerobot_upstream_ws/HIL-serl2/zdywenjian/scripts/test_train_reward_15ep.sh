#!/bin/bash
# 用采集的奖励数据跑一次奖励模型测试训练，验证流程能否跑通。
# 默认：local/so100_reward_data（15 条）、300 步、输出 outputs/reward_classifier_test。
# 若 15 条数据 parquet 损坏，可传参改用 60 条： ./test_train_reward_15ep.sh local/so100_reward_data_60ep 500

set -e
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

REPO_ID="${1:-local/so100_reward_data}"
STEPS="${2:-300}"
OUT_DIR="${3:-outputs/reward_classifier_test}"

echo "=============================================="
echo "  测试训练：奖励模型"
echo "  数据集: $REPO_ID"
echo "  步数:   $STEPS"
echo "  输出:   $OUT_DIR"
echo "=============================================="

lerobot-train --config_path HIL-serl2/configs/reward_classifier_test_15ep.json \
  --dataset.repo_id "$REPO_ID" \
  --steps "$STEPS" \
  --output_dir "$OUT_DIR"
