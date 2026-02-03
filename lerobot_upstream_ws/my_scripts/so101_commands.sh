#!/bin/bash
# SO101 快速命令脚本
# 根据你的配置自动生成

# 设置变量
FOLLOWER_PORT="/dev/ttyACM0"
FOLLOWER_ID="my_so101_follower"
LEADER_PORT="/dev/ttyACM1"
LEADER_ID="my_so101_leader"

# 遥操作
teleoperate() {
    lerobot-teleoperate \
        --robot.type=so101_follower \
        --robot.port=$FOLLOWER_PORT \
        --robot.id=$FOLLOWER_ID \
        --teleop.type=so101_leader \
        --teleop.port=$LEADER_PORT \
        --teleop.id=$LEADER_ID
}

# 录制数据
record() {
    lerobot-record \
        --robot.type=so101_follower \
        --robot.port=$FOLLOWER_PORT \
        --robot.id=$FOLLOWER_ID \
        --teleop.type=so101_leader \
        --teleop.port=$LEADER_PORT \
        --teleop.id=$LEADER_ID \
        --dataset.repo_id=${HF_USER}/so101_dataset \
        --dataset.num_episodes=50 \
        --dataset.single_task="Pick up the block"
}

# 评估模型
eval_model() {
    lerobot-record \
        --robot.type=so101_follower \
        --robot.port=$FOLLOWER_PORT \
        --robot.id=$FOLLOWER_ID \
        --control.policy.path=$1 \
        --dataset.repo_id=${HF_USER}/eval_so101 \
        --dataset.num_episodes=10 \
        --dataset.single_task="Pick up the block"
}

# 使用示例:
# source so101_commands.sh
# teleoperate
# record
# eval_model lerobot/pi05_base
