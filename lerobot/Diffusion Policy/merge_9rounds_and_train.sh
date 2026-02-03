#!/usr/bin/env bash
# 将 9 个 diffusion 数据集合并为一个，再训练 Diffusion Policy
# 数据路径: ~/.cache/huggingface/lerobot/seeedstudio123/diffusion/my_dataset_round_001..009

set -euo pipefail

CACHE_BASE="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion"
AGGREGATED_NAME="diffusion_aggregated_9rounds"
AGGREGATED_ROOT="${CACHE_BASE}/${AGGREGATED_NAME}"
REPO_PREFIX="seeedstudio123/diffusion"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEROBOT_WS="$(cd "${SCRIPT_DIR}/../../lerobot_upstream_ws" && pwd)"
OUTPUT_DIR="${OUTPUT_DIR:-${SCRIPT_DIR}/output}"
STEPS="${STEPS:-50000}"
BATCH_SIZE="${BATCH_SIZE:-32}"

# 检查 9 个 round 目录是否存在
for i in $(seq -w 1 9); do
  ROUND_DIR="${CACHE_BASE}/my_dataset_round_00${i}"
  if [[ ! -d "${ROUND_DIR}" ]]; then
    echo "错误: 未找到 ${ROUND_DIR}"
    exit 1
  fi
done

source "${LEROBOT_WS}/venv_gpu/bin/activate"
cd "${LEROBOT_WS}"

# Step 0: 修正 9 个 round 的 episodes 列名（front/side/top -> base_0_rgb/left_wrist_0_rgb/right_wrist_0_rgb）
echo "=========================================="
echo "修正 9 个 round 的 episodes 列名"
echo "=========================================="
python "${SCRIPT_DIR}/fix_episodes_keys.py"

# Step 1: 合并 9 个数据集（若已存在合并结果可跳过，删除 AGGREGATED_ROOT 后重新合并）
if [[ -d "${AGGREGATED_ROOT}" ]]; then
  echo "合并结果已存在: ${AGGREGATED_ROOT}"
  echo "若要重新合并，请先删除该目录后重试。"
else
  echo "=========================================="
  echo "合并 9 个数据集 -> ${AGGREGATED_ROOT}"
  echo "=========================================="
  python - <<'PY'
import logging
from pathlib import Path
from lerobot.datasets.aggregate import aggregate_datasets

logging.basicConfig(level=logging.INFO)

cache_base = Path("/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion")
repo_ids = [f"seeedstudio123/diffusion/my_dataset_round_00{i}" for i in range(1, 10)]
roots = [cache_base / f"my_dataset_round_00{i}" for i in range(1, 10)]
aggr_repo_id = "seeedstudio123/diffusion_aggregated_9rounds"
aggr_root = cache_base / "diffusion_aggregated_9rounds"

aggregate_datasets(
    repo_ids=repo_ids,
    aggr_repo_id=aggr_repo_id,
    roots=roots,
    aggr_root=aggr_root,
)
print("合并完成:", aggr_root)
PY
fi

# Step 2: 修正合并后数据集的 meta（stats 键名、info 视频 names、state/action 32 维 stats）
echo "=========================================="
echo "修正合并后 meta（stats 键名、state/action 维度）"
echo "=========================================="
python "${SCRIPT_DIR}/fix_aggregated_stats_keys.py"
python "${SCRIPT_DIR}/fix_aggregated_state_action_stats.py"
# 为 info.json 中视频 feature 添加 names（若尚未添加可手动或在此用 sed/python 补全）
python -c "
import json
from pathlib import Path
p = Path('${AGGREGATED_ROOT}/meta/info.json')
if p.exists():
    d = json.load(p.open())
    for k in list(d.get('features', {}).keys()):
        if 'images.' in k and d['features'][k].get('dtype') == 'video' and 'names' not in d['features'][k]:
            d['features'][k]['names'] = ['height', 'width', 'channels']
    json.dump(d, p.open('w'), indent=4)
    print('Updated info.json video names')
"

# Step 2: 使用合并后的数据集训练 Diffusion Policy
echo ""
echo "=========================================="
echo "使用合并数据集训练 Diffusion Policy"
echo "=========================================="
echo "  数据集(本地): ${AGGREGATED_ROOT}"
echo "  输出: ${OUTPUT_DIR}"
echo "  steps: ${STEPS}  batch_size: ${BATCH_SIZE}"
echo "=========================================="

HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --dataset.repo_id=seeedstudio123/diffusion_aggregated_9rounds \
  --dataset.root="${AGGREGATED_ROOT}" \
  --dataset.video_backend=pyav \
  --policy.type=diffusion \
  --policy.device=cuda \
  --policy.push_to_hub=false \
  --output_dir="${OUTPUT_DIR}" \
  --job_name=diffusion_9rounds \
  --steps="${STEPS}" \
  --batch_size="${BATCH_SIZE}" \
  --num_workers=4 \
  --wandb.enable=false \
  "$@"
