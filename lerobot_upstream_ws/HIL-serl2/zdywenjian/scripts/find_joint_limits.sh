#!/bin/bash
# 查找工作空间边界脚本

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "查找 SO101 工作空间边界"
echo "=========================================="
echo "操作说明："
echo "  1. 移动 Leader 臂，让 Follower 臂在任务工作空间内移动"
echo "  2. 记录输出的最大/最小末端执行器位置"
echo "  3. 将这些值用于配置文件中的 end_effector_bounds"
echo "=========================================="

lerobot-find-joint-limits \
  --robot.type=so101_follower \
  --robot.port=/dev/ttyACM0 \
  --robot.id=my_awesome_follower_arm \
  --teleop.type=so101_leader \
  --teleop.port=/dev/ttyACM1 \
  --teleop.id=my_awesome_leader_arm
