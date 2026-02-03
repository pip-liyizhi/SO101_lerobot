#!/bin/bash
# HIL-serl2 Actor 启动脚本

# 设置离线模式（避免网络检查）
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "启动 HIL-serl2 Actor"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "任务: 将番茄放到蓝色杯子里"
echo "=========================================="
echo ""
echo "人类干预提示："
echo "  - 按 L 键切换遥操作/策略（本脚本会写 /tmp/hil_intervention_requested）"
echo "  - 或直接移动主臂（Leader）约 0.5° 即视为遥操作"
echo "  - 按 's' 标记成功并结束本回合（会保存）；按 'ESC' 标记失败并结束本回合"
echo "  - 首次清空此前在线 RL 数据并正式收集：HIL_CLEAR_ONLINE_DATA=1 bash HIL-serl2/scripts/start_actor.sh"
echo "  - 摄像头窗口已开启（display_cameras=true）"
echo "  - 每回合数据会发送到 Learner，Learner 存盘到 output_dir/dataset，并定期保存 checkpoint（新模型）"
echo "  - 新模型在 output_dir/checkpoints/ 与 last 符号链接；Actor 每回合结束后会从 Learner 拉取最新权重"
echo "=========================================="

# 使用 Python 包装脚本运行（确保模块在配置解析前导入）
python HIL-serl2/scripts/run_actor.py
