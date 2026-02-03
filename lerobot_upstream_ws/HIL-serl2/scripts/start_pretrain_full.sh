#!/bin/bash
# 一次性跑完预训练：全量加载 6 万+ 条数据后训练至结束，无需人工干预
# - 启动前检查：数据集、磁盘、输出目录
# - 日志同时输出到终端和文件；失败时自动用 resume 重试一次

# 不使用 set -e，以便下面用 PIPESTATUS 判断 Python 是否失败
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export PYTHONUNBUFFERED=1
export PYTHONIOENCODING=utf-8

WORKSPACE="/home/leaprobotics002/project/lerobot_upstream_ws"
OUTPUT_DIR="${WORKSPACE}/outputs/train/hil_all_rounds_pretrain_full"
DATASET_ROOT="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/hir-serl/hil_all_rounds"
MIN_DISK_GB=20
LOG_FILE="${OUTPUT_DIR}/logs/pretrain_full_$(date +%Y%m%d_%H%M%S).log"

cd "$WORKSPACE" || { echo "错误: 无法进入目录 $WORKSPACE"; exit 1; }
source venv_gpu/bin/activate || { echo "错误: 无法激活 venv_gpu"; exit 1; }

echo "=========================================="
echo "HIL-serl2 预训练（一次性全量）"
echo "=========================================="
echo "配置: HIL-serl2/configs/train_config_hil_all_rounds_pretrain_full.json"
echo "输出: $OUTPUT_DIR"
echo "数据集: $DATASET_ROOT"
echo "日志: $LOG_FILE"
echo "=========================================="

mkdir -p "$OUTPUT_DIR" "${OUTPUT_DIR}/logs"

if [[ ! -d "$DATASET_ROOT" ]]; then
  echo "错误: 数据集目录不存在: $DATASET_ROOT"
  exit 1
fi
if [[ ! -f "$DATASET_ROOT/meta/info.json" ]]; then
  echo "错误: 数据集不完整（缺少 meta/info.json）: $DATASET_ROOT"
  exit 1
fi
echo "数据集检查通过。"

AVAIL_GB=$(df -BG "$OUTPUT_DIR" 2>/dev/null | awk 'NR==2 {gsub(/G/,""); print $4}')
if [[ -n "$AVAIL_GB" ]] && [[ "$AVAIL_GB" -lt "$MIN_DISK_GB" ]]; then
  echo "警告: 磁盘可用空间约 ${AVAIL_GB}G，建议至少 ${MIN_DISK_GB}G；继续运行..."
fi

_run() {
  python HIL-serl2/scripts/run_learner_pretrain_full.py "$@"
}

_run 2>&1 | tee "$LOG_FILE"
RC=${PIPESTATUS[0]}
if [[ "$RC" -eq 0 ]]; then
  echo "=========================================="
  echo "预训练正常结束。"
  echo "=========================================="
  exit 0
fi

echo "=========================================="
echo "首次运行异常退出 (exit $RC)，使用 resume 重试一次..."
echo "=========================================="
export PRETRAIN_FULL_RESUME=1
_run 2>&1 | tee -a "$LOG_FILE"
RC=${PIPESTATUS[0]}
if [[ "$RC" -eq 0 ]]; then
  echo "=========================================="
  echo "预训练在重试后正常结束。"
  echo "=========================================="
  exit 0
fi

echo "=========================================="
echo "预训练在重试后仍失败，请查看日志: $LOG_FILE"
echo "=========================================="
exit 1
