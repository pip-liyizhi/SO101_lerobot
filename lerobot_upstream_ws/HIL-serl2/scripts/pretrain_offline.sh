#!/bin/bash
# HIL-serl2 离线预训练脚本（不需要机械臂）
# 使用已有的9个数据集进行预训练

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 注意：暂时不设置 HF_HUB_OFFLINE=1，因为数据集加载需要访问 API 获取版本信息
# 但数据集本身已经在本地缓存，不会下载新数据
export TRANSFORMERS_OFFLINE=1

echo "=========================================="
echo "HIL-serl2 离线预训练（不需要机械臂）"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "数据集: seeedstudio123/hilserl_tomato_to_cup_9rounds"
echo "任务: 将番茄放到蓝色杯子里"
echo "数据量: 62,368 帧, 187 回合"
echo ""
echo "说明："
echo "  - 这是离线预训练阶段，只需要 Learner"
echo "  - 不需要启动 Actor，不需要操作机械臂"
echo "  - 使用已有的9个数据集进行训练（数据已在本地）"
echo "  - 训练完成后，可以使用预训练模型进行在线训练"
echo "=========================================="
echo ""

# 使用 Python 包装脚本运行 Learner（只进行离线训练）
python HIL-serl2/scripts/run_learner.py
