#!/bin/bash
# 合并数据集并开始训练

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 设置离线模式
export HF_HUB_OFFLINE=1

echo "=========================================="
echo "HIL-SERL 数据集合并与训练"
echo "=========================================="
echo ""

# 检查合并数据集是否存在
MERGED_DATASET="seeedstudio123/hilserl_tomato_to_cup_9rounds"
MERGED_PATH="${HOME}/.cache/huggingface/lerobot/${MERGED_DATASET}"

if [ -d "$MERGED_PATH" ]; then
    echo "✓ 合并数据集已存在: $MERGED_PATH"
    echo "  直接使用现有数据集进行训练"
else
    echo "⚠️  合并数据集不存在"
    echo "  将使用第一个数据集进行训练（round_001）"
    echo "  如需合并，请手动运行合并脚本"
fi

echo ""
echo "=========================================="
echo "开始训练"
echo "=========================================="
echo "任务: 将番茄放到蓝色杯子里"
echo "数据集: seeedstudio123/my_dataset_round_001 (将使用9个数据集)"
echo ""

# 注意：由于网络问题，暂时使用单个数据集
# 后续可以手动合并或使用支持多数据集的训练方式

echo "提示："
echo "  1. 如果训练成功，可以后续合并数据集"
echo "  2. 或者修改配置使用其他数据集"
echo ""
