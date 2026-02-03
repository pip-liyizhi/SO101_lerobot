#!/bin/bash
# HIL-serl2 Learner 启动脚本（带导入补丁）

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 确保串口权限
sudo chmod 666 /dev/ttyACM* 2>/dev/null

# 先导入所有必要的模块
python HIL-serl2/scripts/patch_imports.py

echo "=========================================="
echo "启动 HIL-serl2 Learner"
echo "=========================================="
echo "配置文件: HIL-serl2/configs/train_config_hilserl.json"
echo "=========================================="

# 在 Python 中导入模块后再运行 learner
python -c "
# 导入所有必要的模块
from lerobot.robots import so101_follower
from lerobot.teleoperators import so101_leader
from lerobot.cameras import opencv

# 运行 learner
import sys
sys.argv = ['learner', '--config_path', 'HIL-serl2/configs/train_config_hilserl.json']
from lerobot.rl.learner import train_cli
train_cli()
"
