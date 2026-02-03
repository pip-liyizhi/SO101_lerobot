#!/bin/bash
# 预训练状态监控脚本（持续监控直到完成）

LOG_FILE="/tmp/hilserl_pretrain.log"
MAX_WAIT_HOURS=24  # 最大等待24小时
CHECK_INTERVAL=300  # 每5分钟检查一次

echo "=========================================="
echo "HIL-SERL 预训练监控"
echo "=========================================="
echo "日志文件: $LOG_FILE"
echo "检查间隔: $CHECK_INTERVAL 秒"
echo ""

# 检查进程
if ! pgrep -f "run_learner" > /dev/null; then
    echo "❌ 预训练进程未运行"
    echo "查看日志: tail -100 $LOG_FILE"
    exit 1
fi

echo "✅ 预训练进程正在运行"
echo ""

# 持续监控
start_time=$(date +%s)
last_step=0
consecutive_no_progress=0

while true; do
    # 检查进程是否还在运行
    if ! pgrep -f "run_learner" > /dev/null; then
        echo ""
        echo "=========================================="
        echo "预训练进程已停止"
        echo "=========================================="
        echo ""
        echo "最后50行日志:"
        tail -50 "$LOG_FILE"
        echo ""
        echo "检查是否有错误:"
        grep -i "error\|exception\|failed" "$LOG_FILE" | tail -10
        echo ""
        echo "检查训练步数:"
        grep -E "Step [0-9]+" "$LOG_FILE" | tail -5
        break
    fi
    
    # 检查训练进度
    current_step=$(grep -E "Step [0-9]+" "$LOG_FILE" | tail -1 | grep -oE "Step [0-9]+" | grep -oE "[0-9]+" || echo "0")
    
    if [ "$current_step" != "0" ] && [ "$current_step" != "$last_step" ]; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] 训练进行中... Step: $current_step / 100000"
        last_step=$current_step
        consecutive_no_progress=0
    else
        consecutive_no_progress=$((consecutive_no_progress + 1))
        if [ $consecutive_no_progress -ge 12 ]; then  # 1小时无进展
            echo "[$(date '+%Y-%m-%d %H:%M:%S')] ⚠️  警告: 1小时无训练进展"
        fi
    fi
    
    # 检查是否完成
    if grep -q "Training completed\|训练完成\|100000/100000" "$LOG_FILE"; then
        echo ""
        echo "=========================================="
        echo "✅ 预训练完成！"
        echo "=========================================="
        echo ""
        echo "最后训练信息:"
        grep -E "Step|loss" "$LOG_FILE" | tail -10
        echo ""
        echo "检查点位置:"
        ls -lh outputs/train/hilserl_tomato_cup_9rounds/checkpoints/ 2>/dev/null | tail -5
        break
    fi
    
    # 检查运行时间
    elapsed=$(($(date +%s) - start_time))
    elapsed_hours=$((elapsed / 3600))
    if [ $elapsed_hours -ge $MAX_WAIT_HOURS ]; then
        echo ""
        echo "⚠️  已达到最大等待时间 ($MAX_WAIT_HOURS 小时)"
        echo "当前状态:"
        tail -20 "$LOG_FILE"
        break
    fi
    
    sleep $CHECK_INTERVAL
done

echo ""
echo "监控结束"
