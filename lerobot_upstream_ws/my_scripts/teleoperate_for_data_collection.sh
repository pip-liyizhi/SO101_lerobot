#!/bin/bash
# 遥操作测试脚本 - 用于数据采集前的测试
# 遵循官方教程，使用标准 lerobot-teleoperate 命令

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

echo "=========================================="
echo "开始遥操作测试"
echo "=========================================="
echo "Follower 端口: /dev/ttyACM0"
echo "Leader 端口: /dev/ttyACM1"
echo "摄像头（物理位置）：front=夹爪末端(video0), side=左侧(video2), top=俯视(video8)"
echo "=========================================="
echo ""

# 三个摄像头：video0=夹爪末端, video2=机械臂左侧, video8=俯视
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_awesome_follower_arm \
    --robot.cameras="{ front: {type: opencv, index_or_path: /dev/video0, width: 640, height: 480, fps: 30}, side: {type: opencv, index_or_path: /dev/video2, width: 640, height: 480, fps: 30, fourcc: \"MJPG\"}, top: {type: opencv, index_or_path: /dev/video8, width: 640, height: 400, fps: 30}}" \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_awesome_leader_arm \
    --display_data=true
