#!/bin/bash
# 使用 policy_train.json 启动 HIL-serl2 Learner（SO-100 + gamepad）

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 Learner (policy_train.json)"
echo "=========================================="
echo "配置: HIL-serl2/configs/policy_train.json"
echo "请确保 dataset.repo_id 与 reward_classifier.pretrained_path 已填写"
echo "若报 output_dir 已存在：删除该目录后重跑，或将 config 中 resume 改为 true 继续训练"
echo "=========================================="

# 用包装脚本启动，确保 so101_follower/so101_leader 在解析配置前已注册
python HIL-serl2/scripts/run_learner_policy_train.py
