#!/bin/bash
# 多轮数据采集脚本：自动按“轮次”创建多个数据集

cd /home/leaprobotics002/project/lerobot_upstream_ws || exit 1
source venv_gpu/bin/activate

# 参数说明
# $1 base_repo_id   例如：seeedstudio123/my_dataset
# $2 rounds         轮次数量，默认 3
# $3 episodes       每轮回合数，默认 25
# $4 task           任务描述
# $5 episode_time_s 每回合时长（秒）
# $6 reset_time_s   场景恢复时长（秒）
# $7 start_index    轮次起始编号，默认 1

BASE_REPO_ID="${1:-seeedstudio123/my_dataset}"
ROUNDS="${2:-3}"
EPISODES="${3:-25}"
TASK_DESC="${4:-Grab the black cube}"
EPISODE_TIME_S="${5:-30}"
RESET_TIME_S="${6:-30}"
START_INDEX="${7:-1}"

echo "=========================================="
echo "多轮数据采集"
echo "=========================================="
echo "基础数据集名: ${BASE_REPO_ID}"
echo "轮次数量: ${ROUNDS}"
echo "每轮回合数: ${EPISODES}"
echo "任务描述: ${TASK_DESC}"
echo "每回合时长: ${EPISODE_TIME_S} 秒"
echo "重置时间: ${RESET_TIME_S} 秒"
echo "轮次起始编号: ${START_INDEX}"
echo "=========================================="
echo ""

for ((i=0; i<ROUNDS; i++)); do
    round_index=$((START_INDEX + i))
    round_id=$(printf "%03d" "${round_index}")
    dataset_repo_id="${BASE_REPO_ID}_round_${round_id}"

    echo "=========================================="
    echo "开始第 ${round_index}/${ROUNDS} 轮采集"
    echo "数据集名称: ${dataset_repo_id}"
    echo "=========================================="
    echo ""

    ./my_scripts/record_dataset.sh \
        "${dataset_repo_id}" \
        "${EPISODES}" \
        "${TASK_DESC}" \
        "${EPISODE_TIME_S}" \
        "${RESET_TIME_S}"

    echo ""
    echo "✓ 第 ${round_index} 轮采集完成"
    echo ""
done

echo "=========================================="
echo "所有轮次采集完成"
echo "=========================================="
