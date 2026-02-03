# Pi 0.5 快速开始

快速部署和测试 Pi 0.5 的步骤指南。

## 🚀 三步快速开始

### 步骤 1: 安装和验证环境

```bash
cd lerobot

# 如果还没有基础环境，先安装
./setup_env.sh

# 激活虚拟环境
source venv/bin/activate

# 安装 Pi 0.5 依赖
chmod +x scripts/setup_pi05.sh
./scripts/setup_pi05.sh

# 测试环境
python my_scripts/test_pi05_env.py
```

### 步骤 2: 配置 Hugging Face Hub

```bash
# 登录（需要 token: https://huggingface.co/settings/tokens）
huggingface-cli login --token YOUR_TOKEN

# 验证
huggingface-cli whoami
export HF_USER=$(huggingface-cli whoami | head -n 1)
```

### 步骤 3: 测试预训练模型

使用官方预训练模型进行快速测试：

```bash
# 评估预训练模型（需要连接机器人）
python my_scripts/eval_pi05.py \
    --policy_path=lerobot/pi05_base \
    --robot_type=your_robot_type \
    --robot_port=/dev/ttyUSB0 \
    --robot_id=my_robot \
    --num_episodes=1 \
    --task_description="Test task"
```

## 📝 完整训练流程

### 1. 准备数据集

确保你有一个 LeRobotDataset 格式的数据集：

```bash
# 使用现有数据集
export DATASET_ID="lerobot/aloha_mobile_cabinet"

# 或使用你自己的数据集
export DATASET_ID="${HF_USER}/your_dataset"
```

### 2. 训练模型

```bash
source venv/bin/activate

python my_scripts/train_pi05.py \
    --dataset.repo_id=${DATASET_ID} \
    --output_dir=outputs/train/pi05 \
    --pretrained_path=lerobot/pi05_base \
    --device=cuda \
    --batch_size=32 \
    --steps=3000 \
    --dtype=bfloat16 \
    --compile_model \
    --gradient_checkpointing \
    --wandb.enable
```

### 3. 评估训练好的模型

```bash
python my_scripts/eval_pi05.py \
    --policy_path=outputs/train/pi05/checkpoints/last/pretrained_model \
    --robot_type=your_robot_type \
    --robot_port=/dev/ttyUSB0 \
    --robot_id=my_robot \
    --dataset.repo_id=${HF_USER}/eval_pi05 \
    --num_episodes=10 \
    --task_description="Your task"
```

## ⚙️ 配置选项

### 低显存配置（< 16GB）

```bash
python my_scripts/train_pi05.py \
    --dataset.repo_id=${DATASET_ID} \
    --pretrained_path=lerobot/pi05_base \
    --device=cuda \
    --batch_size=16 \
    --dtype=float16 \
    --freeze_vision_encoder \
    --gradient_checkpointing
```

### 快速测试配置

```bash
python my_scripts/train_pi05.py \
    --dataset.repo_id=${DATASET_ID} \
    --pretrained_path=lerobot/pi05_base \
    --device=cuda \
    --batch_size=32 \
    --steps=100 \
    --dtype=bfloat16 \
    --wandb.enable=false
```

## 🔍 验证检查清单

- [ ] LeRobot 已安装
- [ ] Pi 0.5 依赖已安装 (`pip install -e ".[pi]"`)
- [ ] Hugging Face Hub 已登录
- [ ] CUDA 可用（`python -c "import torch; print(torch.cuda.is_available())"`）
- [ ] 预训练模型可访问（`python my_scripts/test_pi05_env.py`）
- [ ] 数据集已准备
- [ ] 机器人已连接和校准（如果评估）

## 📚 更多信息

- 详细文档: [PI05_DEPLOYMENT.md](./PI05_DEPLOYMENT.md)
- 官方文档: https://huggingface.co/docs/lerobot/pi05
- 问题反馈: [Discord](https://discord.com/invite/s3KuuzsPFb)
