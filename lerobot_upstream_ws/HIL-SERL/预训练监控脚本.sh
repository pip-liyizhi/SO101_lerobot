#!/bin/bash
# HIL-SERL 预训练监控脚本

LOG_FILE="/tmp/hilserl_pretrain.log"

echo "=========================================="
echo "HIL-SERL 预训练监控"
echo "=========================================="
echo ""

# 检查进程是否运行
if pgrep -f "run_learner" > /dev/null; then
    echo "✅ 预训练进程正在运行"
    echo "进程信息:"
    ps aux | grep "run_learner" | grep -v grep
    echo ""
else
    echo "❌ 预训练进程未运行"
    echo ""
fi

# 显示最新日志
echo "最新训练日志（最后30行）:"
echo "----------------------------------------"
tail -30 "$LOG_FILE"
echo ""

# 显示关键信息
echo "关键信息:"
echo "----------------------------------------"
echo "训练步数:"
grep -E "Step [0-9]+" "$LOG_FILE" | tail -3

echo ""
echo "Loss 值:"
grep -E "loss" "$LOG_FILE" | tail -3

echo ""
echo "Buffer 信息:"
grep -E "buffer|Buffer" "$LOG_FILE" | tail -3

echo ""
echo "错误信息:"
grep -i "error\|exception\|failed" "$LOG_FILE" | tail -5

echo ""
echo "=========================================="
echo "实时监控: tail -f $LOG_FILE"
echo "=========================================="
