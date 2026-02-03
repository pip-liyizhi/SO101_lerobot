#!/bin/bash
# 后台监控预训练：检测到进程退出或致命错误则自动修复并重启，直到至少保存 020000 checkpoint。
# 无需人工干预，全权接管直至训练成功。

WORKSPACE="/home/leaprobotics002/project/lerobot_upstream_ws"
CONFIG_JSON="${WORKSPACE}/HIL-serl2/configs/train_config_hil_pretrain.json"
STATE_FILE="${WORKSPACE}/HIL-serl2/scripts/.monitor_pretrain_state"
MONITOR_LOG="${WORKSPACE}/outputs/train/monitor_pretrain.log"
SUCCESS_MARKER="${WORKSPACE}/outputs/train/.pretrain_success"
CHECK_INTERVAL=90
# 成功条件：任意预训练输出目录下存在 checkpoints/020000 或 checkpoints/last
SUCCESS_CKPT="020000"

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export PYTHONUNBUFFERED=1

cd "$WORKSPACE"
source venv_gpu/bin/activate

mkdir -p "$(dirname "$MONITOR_LOG")"
exec >> "$MONITOR_LOG" 2>&1

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

# 查找已有 checkpoint 的目录（优先 last，否则最大步数）
find_best_output_dir() {
  local base="${WORKSPACE}/outputs/train"
  local best=""
  local max_step=0
  for dir in "$base"/hil_pretrain "$base"/hil_pretrain_run* "$base"/hil_all_rounds_pretrain_full "$base"/hil_all_rounds_pretrain_full_run*; do
    [ -d "$dir" ] || continue
    if [ -d "$dir/checkpoints/last" ]; then
      echo "$dir"
      return
    fi
    for ckpt in "$dir"/checkpoints/??????; do
      [ -d "$ckpt" ] || continue
      s="${ckpt##*/}"
      if [ "$s" -gt "$max_step" ] 2>/dev/null; then
        max_step="$s"
        best="$dir"
      fi
    done
  done
  [ -n "$best" ] && echo "$best"
}

# 是否已达成功条件
is_success() {
  [ -f "$SUCCESS_MARKER" ] && return 0
  local base="${WORKSPACE}/outputs/train"
  for dir in "$base"/hil_pretrain "$base"/hil_pretrain_run* "$base"/hil_all_rounds_pretrain_full "$base"/hil_all_rounds_pretrain_full_run*; do
    [ -d "$dir" ] || continue
    [ -d "$dir/checkpoints/$SUCCESS_CKPT" ] || [ -d "$dir/checkpoints/last" ] && { touch "$SUCCESS_MARKER"; return 0; }
  done
  return 1
}

# 更新 config 的 output_dir 和 resume
set_config_resume() {
  local out_dir="$1"
  local res="${2:-true}"
  export MONITOR_CFG_PATH="$CONFIG_JSON" MONITOR_OUT_DIR="$out_dir" MONITOR_RESUME="$res"
  python3 -c '
import json, os
p = os.environ.get("MONITOR_CFG_PATH", "")
d = os.environ.get("MONITOR_OUT_DIR", "")
r = os.environ.get("MONITOR_RESUME", "true").lower() == "true"
if not p: raise SystemExit(1)
with open(p) as f: c = json.load(f)
c["output_dir"] = d
c["resume"] = r
with open(p, "w") as f: json.dump(c, f, indent=2, ensure_ascii=False)
'
}

# 启动预训练（标准脚本）
start_pretrain() {
  cd "$WORKSPACE"
  source venv_gpu/bin/activate
  export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
  python HIL-serl2/scripts/run_learner_pretrain.py
}

# 杀死已有 learner 进程（仅限预训练相关，含 run_learner_pretrain*.py）
kill_learner() {
  pkill -f "run_learner_pretrain" 2>/dev/null || true
  sleep 2
  pkill -9 -f "run_learner_pretrain" 2>/dev/null || true
  sleep 1
}

log "========== 监控启动 =========="

while true; do
  if is_success; then
    log "成功：已检测到 checkpoint，监控结束。"
    exit 0
  fi

  if pgrep -f "run_learner_pretrain" >/dev/null 2>&1; then
    # 进程在跑：检查最近日志是否有致命错误
    run_dir=""
    for d in "$WORKSPACE/outputs/train/hil_pretrain" "$WORKSPACE/outputs/train/hil_pretrain_run"* "$WORKSPACE/outputs/train/hil_all_rounds_pretrain_full" "$WORKSPACE/outputs/train/hil_all_rounds_pretrain_full_run"*; do
      [ -d "$d/logs" ] && run_dir="$d" && break
    done
    if [ -n "$run_dir" ]; then
      last_log=$(ls -t "$run_dir/logs"/*.log 2>/dev/null | head -1)
      if [ -n "$last_log" ]; then
        if tail -100 "$last_log" 2>/dev/null | grep -qE "Traceback|FileExistsError|RuntimeError|Killed|OutOfMemory|CUDA out of memory|exit code [1-9]"; then
          log "检测到日志中的致命错误，准备重启。"
          kill_learner
          best=$(find_best_output_dir)
          if [ -n "$best" ]; then
            log "从已有 checkpoint 续训: $best"
            set_config_resume "$best" "true"
          else
            log "无可用 checkpoint，将从头启动（脚本会自动处理 output_dir）。"
            set_config_resume "$WORKSPACE/outputs/train/hil_pretrain" "false"
          fi
          ( start_pretrain ) &
          sleep 15
          continue
        fi
      fi
    fi
    log "进程运行中，下次检查 ${CHECK_INTERVAL}s 后。"
  else
    # 进程未运行：尝试从最佳 checkpoint 续训或从头启动
    log "预训练进程未运行，尝试启动/续训。"
    kill_learner
    best=$(find_best_output_dir)
    if [ -n "$best" ]; then
      log "从已有 checkpoint 续训: $best"
      set_config_resume "$best" "true"
    else
      log "无已有 checkpoint，从头启动。"
      set_config_resume "$WORKSPACE/outputs/train/hil_pretrain" "false"
    fi
    ( start_pretrain ) &
    sleep 20
  fi

  sleep "$CHECK_INTERVAL"
done
