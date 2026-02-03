#!/bin/bash
# 使用 policy_train.json 启动 HIL-serl2 Actor（SO-100 + gamepad）
# LEROBOT_RL_ROLE=actor 使 config 校验时跳过「output_dir 已存在」检查（目录由 Learner 创建）

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export LEROBOT_RL_ROLE=actor
# 摄像头掉线时抑制 FFmpeg/V4L2 的 ioctl 错误刷屏（video4linux2 VIDIOC_DQBUF: No such device）
export AV_LOG_LEVEL=-8

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "HIL-serl2 Actor (policy_train.json)"
echo "=========================================="
echo "配置: HIL-serl2/configs/policy_train.json"
echo "人类干预：主臂遥操作。按 L 切换自由探索/遥操作，S 成功结束，ESC 失败结束（请在运行本脚本的终端内按键）。"
echo ""
echo "【重要】须先启动 Learner 并等待就绪后再启动本脚本："
echo "  终端1: ./HIL-serl2/scripts/start_learner_policy_train.sh"
echo "  等待终端1出现 \"[LEARNER] gRPC server started\" 后，再在本终端运行本脚本。"
echo "  若用 start_learner.sh 则与 policy_train 不配套，Actor 会连不上。"
echo "=========================================="

python -m lerobot.rl.actor --config_path HIL-serl2/configs/policy_train.json
