#!/bin/bash
# 离线预训练 Learner（hil_all_rounds 数据集，端口 50052）
# 可与在线 RL（start_learner.sh + start_actor.sh）同时运行

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

echo "=========================================="
echo "HIL-serl2 离线预训练 Learner（hil_all_rounds）"
echo "=========================================="
echo "配置: HIL-serl2/configs/train_config_hil_all_rounds_pretrain.json"
echo "端口: 50052（与在线 Learner 50051 不冲突）"
echo "输出: outputs/train/hil_all_rounds_pretrain_run10"
echo "说明: 不需要机械臂，不需要启动 Actor"
echo ""
echo "数据加载: 16 进程 + 分块落盘，目标约 1.5–2 小时内完成 62k 条，随后自动开始训练。"
echo "若中途中断，再次运行本脚本会从已保存的块继续加载。"
echo "=========================================="
echo ""

python HIL-serl2/scripts/run_learner_pretrain.py
