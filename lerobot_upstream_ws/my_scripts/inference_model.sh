#!/bin/bash
# ACT 模型推理脚本
# 使用训练好的模型进行机器人控制

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 模型路径（使用最新训练的"将杯子扶正"任务模型，包含三个摄像头）
# 使用040000检查点（40,000步，最新检查点）
MODEL_PATH="/home/leaprobotics002/project/lerobot_upstream_ws/outputs/train/act_straighten_cup_11rounds_80k_20260126_120830/checkpoints/040000/pretrained_model"

# 推理命令（使用三个摄像头：front, side, top）
python my_scripts/lerobot_record_enhanced.py \
  --robot.type=so101_follower \
  --robot.port=/dev/ttyACM0 \
  --robot.id=my_awesome_follower_arm \
  --robot.cameras="{ front: {type: opencv, index_or_path: /dev/video0, width: 640, height: 480, fps: 30, warmup_s: 3}, side: {type: opencv, index_or_path: /dev/video2, width: 640, height: 480, fps: 30, fourcc: \"MJPG\", warmup_s: 2}, top: {type: opencv, index_or_path: /dev/video8, width: 640, height: 400, fps: 30, warmup_s: 3}}" \
  --policy.path="${MODEL_PATH}" \
  --policy.device=cuda \
  --dataset.repo_id=seeedstudio123/eval_inference_tmp \
  --dataset.num_episodes=1 \
  --dataset.episode_time_s=60 \
  --dataset.reset_time_s=5 \
  --dataset.single_task="Straighten the blue cup" \
  --dataset.push_to_hub=false \
  --dataset.video=true \
  --display_data=true
