#!/bin/bash
# 数据采集脚本 - 遵循官方教程
# 使用标准 lerobot-record 命令，不修改核心代码

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

# 数据集配置（可根据需要修改）
DATASET_REPO_ID="${1:-seeedstudio123/my_dataset}"  # 第一个参数作为数据集名称，默认 seeedstudio123/my_dataset
NUM_EPISODES="${2:-5}"  # 第二个参数作为回合数，默认 5
TASK_DESCRIPTION="${3:-Grab the black cube}"  # 第三个参数作为任务描述，默认 "Grab the black cube"
EPISODE_TIME_S="${4:-30}"  # 第四个参数作为每回合时长（秒），默认 30
RESET_TIME_S="${5:-30}"  # 第五个参数作为重置时间（秒），默认 30

echo "=========================================="
echo "开始数据采集"
echo "=========================================="
echo "Follower 端口: /dev/ttyACM0"
echo "Leader 端口: /dev/ttyACM1"
echo "摄像头配置（物理位置）："
echo "  - front (夹爪末端): /dev/video0"
echo "  - side  (机械臂左侧): /dev/video2 (MJPG)"
echo "  - top   (俯视): /dev/video8"
echo "数据集名称: ${DATASET_REPO_ID}"
echo "回合数: ${NUM_EPISODES}"
echo "任务描述: ${TASK_DESCRIPTION}"
echo "每回合时长: ${EPISODE_TIME_S} 秒"
echo "重置时间: ${RESET_TIME_S} 秒"
echo "=========================================="
echo ""
echo "提示："
echo "  - 按 Enter 键或 →（右箭头）提前结束当前回合并进入下一个"
echo "  - 按 ←（左箭头）取消当前回合并重新录制"
echo "  - 按 ESC 立即停止会话并保存数据集"
echo ""
echo "⚠️  重要：数据采集时，摄像头关键词（front、side、top）必须与训练时保持一致！"
echo ""
echo "数据将保存在: ~/.cache/huggingface/lerobot/${DATASET_REPO_ID}"
echo "=========================================="
echo ""

# 检查数据集目录是否已存在
DATASET_PATH="${HOME}/.cache/huggingface/lerobot/${DATASET_REPO_ID}"
if [ -d "$DATASET_PATH" ]; then
    echo "⚠️  警告: 数据集目录已存在: $DATASET_PATH"
    echo "   选项 1: 删除现有数据集（将丢失所有数据）"
    echo "   选项 2: 使用不同的数据集名称"
    echo "   选项 3: 使用 --resume 参数继续录制（如果支持）"
    echo ""
    read -p "是否删除现有数据集？(y/N): " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "正在删除现有数据集..."
        rm -rf "$DATASET_PATH"
        echo "✓ 已删除"
    else
        echo "❌ 取消操作。请使用不同的数据集名称或手动删除目录。"
        exit 1
    fi
    echo ""
fi

# 使用增强的 lerobot-record 命令（添加 Enter 键支持和回合数显示）
# 三个摄像头物理位置：video0=夹爪末端, video2=机械臂左侧, video8=俯视
python my_scripts/lerobot_record_enhanced.py \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_awesome_follower_arm \
    --robot.cameras="{ front: {type: opencv, index_or_path: /dev/video0, width: 640, height: 480, fps: 30, warmup_s: 2}, side: {type: opencv, index_or_path: /dev/video2, width: 640, height: 480, fps: 30, fourcc: \"MJPG\", warmup_s: 2}, top: {type: opencv, index_or_path: /dev/video8, width: 640, height: 400, fps: 30, warmup_s: 3}}" \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_awesome_leader_arm \
    --display_data=true \
    --dataset.repo_id=${DATASET_REPO_ID} \
    --dataset.num_episodes=${NUM_EPISODES} \
    --dataset.single_task="${TASK_DESCRIPTION}" \
    --dataset.push_to_hub=false \
    --dataset.episode_time_s=${EPISODE_TIME_S} \
    --dataset.reset_time_s=${RESET_TIME_S}

echo ""
echo "=========================================="
echo "数据采集完成！"
echo "数据集保存在: ~/.cache/huggingface/lerobot/${DATASET_REPO_ID}"
echo "=========================================="
