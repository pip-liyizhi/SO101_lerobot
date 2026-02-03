#!/bin/bash
# 检查 Pi 0.5 LoRA 训练状态

echo "============================================================"
echo "Pi 0.5 LoRA 训练状态检查"
echo "============================================================"
echo ""

# 检查训练进程
echo "1. 训练进程:"
if pgrep -f "lerobot-train" > /dev/null; then
    echo "   ✓ 训练进程正在运行"
    ps aux | grep -E "lerobot-train" | grep -v grep | head -1
else
    echo "   ✗ 未找到训练进程"
fi
echo ""

# 检查 GPU 状态
echo "2. GPU 状态:"
nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv,noheader 2>/dev/null | while IFS=',' read -r name mem_used mem_total util temp; do
    echo "   GPU: $name"
    echo "   显存: $mem_used / $mem_total"
    echo "   利用率: $util"
    echo "   温度: $temp"
done
echo ""

# 检查输出目录
echo "3. 训练输出:"
OUTPUT_DIR="/home/leaprobotics002/project/lerobot_upstream_ws/outputs/train/pi05_lora_tomato"
if [ -d "$OUTPUT_DIR" ]; then
    echo "   ✓ 输出目录存在: $OUTPUT_DIR"
    echo "   最新文件:"
    ls -lht "$OUTPUT_DIR" 2>/dev/null | head -5
else
    echo "   ⚠ 输出目录尚未创建（训练可能还在初始化）"
fi
echo ""

# 检查日志文件
echo "4. 日志文件:"
find "$OUTPUT_DIR" -name "*.log" -o -name "trainer_state.json" 2>/dev/null | head -3 | while read logfile; do
    echo "   - $logfile"
    if [ -f "$logfile" ]; then
        echo "     最后更新: $(stat -c %y "$logfile" 2>/dev/null | cut -d'.' -f1)"
    fi
done
echo ""

echo "============================================================"
echo "提示: 使用 'watch -n 1 nvidia-smi' 持续监控 GPU 状态"
echo "============================================================"
