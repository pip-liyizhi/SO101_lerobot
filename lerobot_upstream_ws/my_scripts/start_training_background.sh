#!/bin/bash
# 后台启动 Pi 0.5 LoRA 训练

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 创建日志目录
LOG_DIR="pi05/outputs/pi05_lora_multi_datasets/logs"
mkdir -p "$LOG_DIR"

# 日志文件
LOG_FILE="$LOG_DIR/training_$(date +%Y%m%d_%H%M%S).log"

echo "============================================================"
echo "启动 Pi 0.5 LoRA 训练（后台运行）"
echo "============================================================"
echo "日志文件: $LOG_FILE"
echo ""

# 后台运行训练脚本，输出到日志文件
nohup bash my_scripts/train_pi05_lora_multi_datasets.sh > "$LOG_FILE" 2>&1 &

TRAIN_PID=$!
echo "训练进程 PID: $TRAIN_PID"
echo ""
echo "监控训练："
echo "  tail -f $LOG_FILE"
echo ""
echo "检查进程："
echo "  ps aux | grep $TRAIN_PID"
echo ""
echo "停止训练："
echo "  kill $TRAIN_PID"
echo ""

# 保存 PID
echo $TRAIN_PID > "$LOG_DIR/training.pid"
echo "PID 已保存到: $LOG_DIR/training.pid"

echo "训练已启动！"
