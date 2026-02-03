#!/bin/bash
# HIL-serl2 环境检查脚本

cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

echo "=========================================="
echo "HIL-serl2 环境检查"
echo "=========================================="
echo ""

# 检查 Python 环境
echo "1. 检查 Python 环境..."
python --version
echo ""

# 检查 LeRobot
echo "2. 检查 LeRobot 安装..."
python -c "import lerobot; print(f'   LeRobot 版本: {lerobot.__version__ if hasattr(lerobot, \"__version__\") else \"installed\"}')" 2>&1
echo ""

# 检查必要的模块
echo "3. 检查必要的模块..."
python -c "
modules = [
    ('lerobot.rl.gym_manipulator', 'gym_manipulator'),
    ('lerobot.rl.actor', 'actor'),
    ('lerobot.rl.learner', 'learner'),
    ('lerobot.envs.configs', 'HILSerlRobotEnvConfig'),
    ('lerobot.policies.sac.configuration_sac', 'SACConfig'),
    ('grpc', 'grpc'),
]

for module_path, module_name in modules:
    try:
        if module_path == 'lerobot.envs.configs':
            from lerobot.envs.configs import HILSerlRobotEnvConfig
        elif module_path == 'lerobot.policies.sac.configuration_sac':
            from lerobot.policies.sac.configuration_sac import SACConfig
        elif module_path == 'grpc':
            import grpc
        else:
            __import__(module_path)
        print(f'   ✓ {module_name}')
    except Exception as e:
        print(f'   ✗ {module_name}: {e}')
" 2>&1
echo ""

# 检查配置文件
echo "4. 检查配置文件..."
if [ -f "HIL-serl2/configs/env_config_record.json" ]; then
    echo "   ✓ env_config_record.json 存在"
else
    echo "   ✗ env_config_record.json 不存在"
fi

if [ -f "HIL-serl2/configs/train_config_hilserl.json" ]; then
    echo "   ✓ train_config_hilserl.json 存在"
else
    echo "   ✗ train_config_hilserl.json 不存在"
fi
echo ""

# 检查脚本
echo "5. 检查脚本..."
scripts=("start_learner.sh" "start_actor.sh" "record_demo.sh" "find_joint_limits.sh")
for script in "${scripts[@]}"; do
    if [ -f "HIL-serl2/scripts/$script" ] && [ -x "HIL-serl2/scripts/$script" ]; then
        echo "   ✓ $script (可执行)"
    elif [ -f "HIL-serl2/scripts/$script" ]; then
        echo "   ⚠ $script (存在但不可执行)"
    else
        echo "   ✗ $script (不存在)"
    fi
done
echo ""

# 检查硬件连接
echo "6. 检查硬件连接..."
if [ -e "/dev/ttyACM0" ]; then
    echo "   ✓ /dev/ttyACM0 (Follower) 存在"
else
    echo "   ✗ /dev/ttyACM0 (Follower) 不存在"
fi

if [ -e "/dev/ttyACM1" ]; then
    echo "   ✓ /dev/ttyACM1 (Leader) 存在"
else
    echo "   ✗ /dev/ttyACM1 (Leader) 不存在"
fi

if [ -e "/dev/video0" ]; then
    echo "   ✓ /dev/video0 (front 摄像头) 存在"
else
    echo "   ✗ /dev/video0 (front 摄像头) 不存在"
fi

if [ -e "/dev/video2" ]; then
    echo "   ✓ /dev/video2 (side 摄像头) 存在"
else
    echo "   ✗ /dev/video2 (side 摄像头) 不存在"
fi
echo ""

# 检查 GPU
echo "7. 检查 GPU..."
python -c "
import torch
if torch.cuda.is_available():
    print(f'   ✓ CUDA 可用')
    print(f'   GPU 数量: {torch.cuda.device_count()}')
    print(f'   当前 GPU: {torch.cuda.get_device_name(0)}')
else:
    print('   ✗ CUDA 不可用')
" 2>&1
echo ""

echo "=========================================="
echo "环境检查完成"
echo "=========================================="
