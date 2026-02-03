#!/bin/bash
# 实时展示预训练数据加载进度：优先读 loading_progress.txt，否则从 learner 日志解析 "Offline buffer loading"

WORKSPACE="/home/leaprobotics002/project/lerobot_upstream_ws"
OUT_BASE="${WORKSPACE}/outputs/train"

# 查找最近的预训练输出目录（含 logs）
find_latest_run() {
  for name in hil_all_rounds_pretrain_full_run2 hil_all_rounds_pretrain_full_run3 hil_all_rounds_pretrain_full hil_pretrain hil_pretrain_run2; do
    [ -d "$OUT_BASE/$name/logs" ] && echo "$OUT_BASE/$name" && return
  done
  ls -td "$OUT_BASE"/hil_all_rounds_pretrain_full_run* "$OUT_BASE"/hil_pretrain* 2>/dev/null | head -1
}

RUN_DIR=$(find_latest_run)
[ -z "$RUN_DIR" ] && { echo "未找到预训练输出目录"; exit 1; }

PROGRESS_FILE="${RUN_DIR}/logs/loading_progress.txt"
LEARNER_LOG="${RUN_DIR}/logs/learner_train_process_"*.log
LEARNER_LOG=$(echo $LEARNER_LOG)
[ -f "$LEARNER_LOG" ] || LEARNER_LOG="${RUN_DIR}/logs/learner_hil_all_rounds_pretrain_full.log"
[ -f "$LEARNER_LOG" ] || LEARNER_LOG="${RUN_DIR}/logs/learner_hil_pretrain.log"

echo "监控目录: $RUN_DIR"
echo "----------------------------------------"

if [ -f "$PROGRESS_FILE" ]; then
  echo "从 loading_progress.txt 实时显示（每行: 已加载 / 总数 / 百分比）"
  echo "----------------------------------------"
  tail -f "$PROGRESS_FILE" | while read -r line; do
    IFS=$'\t' read -r loaded total pct <<< "$line"
    [ -n "$total" ] && [ "$total" -gt 0 ] 2>/dev/null || continue
    bar_len=40
    filled=$((loaded * bar_len / total))
    printf "\r[%*s%*s] %d / %d (%.1f%%) " "$filled" "" "$((bar_len - filled))" "" "$loaded" "$total" "$pct"
  done
else
  echo "无 loading_progress.txt，从日志解析 'Offline buffer loading'（每 3 秒刷新）"
  echo "----------------------------------------"
  total=62368
  while true; do
    last=$(grep -oE "Offline buffer loading: [0-9]+ / [0-9]+" "$LEARNER_LOG" 2>/dev/null | tail -1)
    if [ -n "$last" ]; then
      loaded=$(echo "$last" | grep -oE "[0-9]+ /" | tr -d ' /')
      tot=$(echo "$last" | grep -oE "/ [0-9]+" | tr -d '/ ')
      [ -n "$tot" ] && total=$tot
      [ -n "$loaded" ] && pct=$((loaded * 1000 / total)) && pct="${pct%?}.${pct: -1}"
      bar_len=40
      filled=$((loaded * bar_len / total))
      printf "\r[%*s%*s] %d / %d (%s%%) " "$filled" "" "$((bar_len - filled))" "" "$loaded" "$total" "$pct"
    else
      printf "\r等待加载进度... (检查 %s)    " "$LEARNER_LOG"
    fi
    sleep 3
  done
fi
