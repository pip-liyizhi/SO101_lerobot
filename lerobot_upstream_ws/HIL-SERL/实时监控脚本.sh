#!/bin/bash
# HIL-SERL 训练实时监控脚本

LOG_FILE="/tmp/hilserl_pretrain.log"
TRAIN_LOG_DIR="/home/leaprobotics002/project/lerobot_upstream_ws/outputs/train/2026-01-26/14-47-17_hilserl_tomato_cup_9rounds/logs"
OUTPUT_DIR="/home/leaprobotics002/project/lerobot_upstream_ws/outputs/train/2026-01-26/14-47-17_hilserl_tomato_cup_9rounds"

echo "=========================================="
echo "HIL-SERL 训练实时监控"
echo "=========================================="
echo ""

# 1. 检查进程状态
echo "【1】进程状态："
if ps aux | grep "run_learner" | grep -v grep > /dev/null; then
    PID=$(ps aux | grep "run_learner" | grep -v grep | awk '{print $2}')
    ETIME=$(ps -p $PID -o etime= 2>/dev/null | tr -d ' ')
    CPU=$(ps -p $PID -o pcpu= 2>/dev/null | tr -d ' ')
    MEM=$(ps -p $PID -o pmem= 2>/dev/null | tr -d ' ')
    echo "  ✅ 进程运行中 (PID: $PID)"
    echo "  - 运行时间: $ETIME"
    echo "  - CPU使用: ${CPU}%"
    echo "  - 内存使用: ${MEM}%"
else
    echo "  ❌ 进程未运行"
fi
echo ""

# 2. 检查资源使用
echo "【2】资源使用："
FREE_OUT=$(free -h | head -2 | tail -1)
AVAIL=$(echo $FREE_OUT | awk '{print $7}')
USED=$(echo $FREE_OUT | awk '{print $3}')
echo "  - 系统内存: $USED / 31Gi (可用: $AVAIL)"

if command -v nvidia-smi &> /dev/null; then
    GPU_INFO=$(nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits 2>/dev/null)
    if [ ! -z "$GPU_INFO" ]; then
        GPU_MEM=$(echo $GPU_INFO | awk '{print $1}')
        GPU_TOTAL=$(echo $GPU_INFO | awk '{print $2}')
        GPU_UTIL=$(echo $GPU_INFO | awk '{print $3}')
        echo "  - GPU内存: ${GPU_MEM}MB / ${GPU_TOTAL}MB"
        echo "  - GPU利用率: ${GPU_UTIL}%"
    fi
fi
echo ""

# 3. 检查训练进度
echo "【3】训练进度："
if [ -f "$LOG_FILE" ]; then
    # 检查是否有训练步骤
    STEPS=$(grep -E "Step [0-9]+" "$LOG_FILE" | tail -1)
    if [ ! -z "$STEPS" ]; then
        echo "  ✅ 训练进行中"
        echo "  - 最新步骤: $STEPS"
    else
        echo "  ⏳ 等待训练开始或检查日志"
    fi
    
    # 检查数据加载
    LOADING=$(grep -E "Loading dataset chunks.*100%" "$LOG_FILE" | tail -1)
    if [ ! -z "$LOADING" ]; then
        echo "  ✅ 数据加载完成"
    fi
fi

# 检查训练日志
if [ -d "$TRAIN_LOG_DIR" ]; then
    TRAIN_LOG=$(find "$TRAIN_LOG_DIR" -name "*.log" | head -1)
    if [ ! -z "$TRAIN_LOG" ] && [ -f "$TRAIN_LOG" ]; then
        TRAIN_STEPS=$(grep -E "Step [0-9]+|optimization_step" "$TRAIN_LOG" | tail -1)
        if [ ! -z "$TRAIN_STEPS" ]; then
            echo "  ✅ 训练步骤: $TRAIN_STEPS"
        fi
    fi
fi
echo ""

# 4. 检查检查点
echo "【4】检查点："
if [ -d "$OUTPUT_DIR/checkpoints" ]; then
    CHECKPOINTS=$(find "$OUTPUT_DIR/checkpoints" -type d -name "[0-9]*" 2>/dev/null | wc -l)
    if [ "$CHECKPOINTS" -gt 0 ]; then
        LATEST=$(find "$OUTPUT_DIR/checkpoints" -type d -name "[0-9]*" 2>/dev/null | sort -V | tail -1 | xargs basename)
        echo "  ✅ 检查点数量: $CHECKPOINTS"
        echo "  - 最新检查点: $LATEST"
    else
        echo "  ⏳ 暂无检查点（每20,000步保存一次）"
    fi
else
    echo "  ⏳ 检查点目录不存在"
fi
echo ""

# 5. 最新日志
echo "【5】最新日志（最后5行）："
if [ -f "$LOG_FILE" ]; then
    tail -5 "$LOG_FILE" | sed 's/^/  /'
else
    echo "  日志文件不存在"
fi
echo ""

echo "=========================================="
echo "监控时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="
