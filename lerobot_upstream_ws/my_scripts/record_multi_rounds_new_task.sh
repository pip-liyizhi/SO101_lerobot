#!/bin/bash
# 新任务多轮数据采集脚本
# 用法: ./record_multi_rounds_new_task.sh <任务名称> [轮数] [每轮回合数] [任务描述] [每回合时长] [重置时间] [起始轮次]
# 示例: ./record_multi_rounds_new_task.sh pick_and_place 5 25 "Pick and place the cube" 30 5 1
# 示例: ./record_multi_rounds_new_task.sh pick_and_place 5 25 "Pick and place the cube" 30 5 3  # 从第3轮开始

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 参数配置
TASK_NAME="${1}"
if [ -z "$TASK_NAME" ]; then
    echo "❌ 错误: 请指定任务名称"
    echo "用法: ./record_multi_rounds_new_task.sh <任务名称> [轮数] [每轮回合数] [任务描述] [每回合时长] [重置时间] [起始轮次]"
    echo "示例: ./record_multi_rounds_new_task.sh pick_and_place 5 25 \"Pick and place the cube\" 30 5 1"
    echo "示例: ./record_multi_rounds_new_task.sh pick_and_place 5 25 \"Pick and place the cube\" 30 5 3  # 从第3轮开始"
    exit 1
fi

ROUNDS="${2:-5}"  # 默认 5 轮
EPISODES_PER_ROUND="${3:-25}"  # 默认每轮 25 回合
TASK_DESC="${4:-${TASK_NAME}}"
EPISODE_TIME_S="${5:-30}"  # 默认 30 秒
RESET_TIME_S="${6:-5}"  # 默认 5 秒
START_ROUND="${7:-1}"  # 默认从第1轮开始

echo "=========================================="
echo "📹 新任务多轮数据采集"
echo "=========================================="
echo "任务名称: ${TASK_NAME}"
echo "总轮数: ${ROUNDS}"
echo "起始轮次: ${START_ROUND}"
echo "每轮回合数: ${EPISODES_PER_ROUND}"
echo "任务描述: ${TASK_DESC}"
echo "=========================================="
echo ""

# 循环采集多轮数据（从START_ROUND开始）
END_ROUND=$((START_ROUND + ROUNDS - 1))
for i in $(seq -f "%03g" ${START_ROUND} ${END_ROUND}); do
    ROUND_DATASET="seeedstudio123/task_${TASK_NAME}_round_${i}"
    
    echo ""
    echo "=========================================="
    echo "🔄 开始第 ${i} 轮数据采集 (共 ${ROUNDS} 轮，从第 ${START_ROUND} 轮开始)"
    echo "数据集: ${ROUND_DATASET}"
    echo "=========================================="
    
    # 检查数据集是否已存在
    DATASET_PATH="${HOME}/.cache/huggingface/lerobot/${ROUND_DATASET}"
    if [ -d "$DATASET_PATH" ]; then
        echo "⚠️  警告: 数据集目录已存在: $DATASET_PATH"
        read -p "是否删除并重新采集？(y/N): " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$DATASET_PATH"
            echo "✓ 已删除"
        else
            echo "⏭️  跳过第 ${i} 轮"
            continue
        fi
    fi
    
    # 调用单轮采集脚本
    python my_scripts/lerobot_record_enhanced.py \
        --robot.type=so101_follower \
        --robot.port=/dev/ttyACM0 \
        --robot.id=my_awesome_follower_arm \
        --robot.cameras="{ front: {type: opencv, index_or_path: /dev/video0, width: 640, height: 480, fps: 30, warmup_s: 3}, side: {type: opencv, index_or_path: /dev/video2, width: 640, height: 480, fps: 30, fourcc: \"MJPG\", warmup_s: 2}, top: {type: opencv, index_or_path: /dev/video8, width: 640, height: 400, fps: 30, warmup_s: 3}}" \
        --teleop.type=so101_leader \
        --teleop.port=/dev/ttyACM1 \
        --teleop.id=my_awesome_leader_arm \
        --display_data=true \
        --dataset.repo_id=${ROUND_DATASET} \
        --dataset.num_episodes=${EPISODES_PER_ROUND} \
        --dataset.single_task="${TASK_DESC}" \
        --dataset.push_to_hub=false \
        --dataset.episode_time_s=${EPISODE_TIME_S} \
        --dataset.reset_time_s=${RESET_TIME_S}
    
    if [ $? -eq 0 ]; then
        echo "✅ 第 ${i} 轮数据采集完成"
    else
        echo "❌ 第 ${i} 轮数据采集失败"
        read -p "是否继续下一轮？(Y/n): " -n 1 -r
        echo ""
        if [[ ! $REPLY =~ ^[Nn]$ ]]; then
            continue
        else
            echo "停止采集"
            exit 1
        fi
    fi
done

echo ""
echo "=========================================="
echo "🎉 所有轮次数据采集完成！"
echo "数据集保存在: ~/.cache/huggingface/lerobot/seeedstudio123/task_${TASK_NAME}_round_XXX"
echo "=========================================="
