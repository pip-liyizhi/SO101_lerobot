# Pi 0.5 部署指南

基于 [官方文档](https://huggingface.co/docs/lerobot/pi05) 的 Pi 0.5 完整部署指南。

## 📋 目录

1. [环境准备](#环境准备)
2. [安装和验证](#安装和验证)
3. [训练模型](#训练模型)
4. [评估模型](#评估模型)
5. [常见问题](#常见问题)

## 🚀 环境准备

### 1. 安装基础环境

如果还没有安装 LeRobot 基础环境，先运行：

```bash
cd lerobot
./setup_env.sh
source venv/bin/activate
```

### 2. 安装 Pi 0.5 依赖

Pi 0.5 需要额外的依赖，运行：

```bash
# 方式1: 使用自动脚本（推荐）
chmod +x scripts/setup_pi05.sh
./scripts/setup_pi05.sh

# 方式2: 手动安装
cd lerobot  # 进入 LeRobot 源代码目录
pip install -e ".[pi]"
cd ..
```

**注意**: 对于 lerobot 0.4.0，需要使用：
```bash
pip install "lerobot[pi]@git+https://github.com/huggingface/lerobot.git"
```

### 3. 配置 Hugging Face Hub

```bash
# 登录 Hugging Face Hub
huggingface-cli login --token YOUR_TOKEN

# 验证登录
huggingface-cli whoami
```

获取 token: https://huggingface.co/settings/tokens

## ✅ 安装和验证

### 运行环境测试

```bash
source venv/bin/activate
python my_scripts/test_pi05_env.py
```

这个脚本会检查：
- ✓ LeRobot 和 Pi 0.5 模块导入
- ✓ PyTorch 和 CUDA 可用性
- ✓ 预训练模型访问
- ✓ CLI 工具可用性

### 手动验证

```python
# 测试导入
from lerobot.common.policies.pi05.modeling_pi05 import Pi05Policy
print("✓ Pi 0.5 模块可用")

# 测试 CUDA
import torch
print(f"CUDA 可用: {torch.cuda.is_available()}")
```

## 🎓 训练模型

### 快速开始

使用官方推荐的训练命令：

```bash
source venv/bin/activate

python my_scripts/train_pi05.py \
    --dataset.repo_id=YOUR_USERNAME/your_dataset \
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

### 使用 CLI 工具

```bash
lerobot-train \
    --dataset.repo_id=YOUR_USERNAME/your_dataset \
    --policy.type=pi05 \
    --output_dir=./outputs/pi05_training \
    --job_name=pi05_training \
    --policy.pretrained_path=lerobot/pi05_base \
    --policy.compile_model=true \
    --policy.gradient_checkpointing=true \
    --wandb.enable=true \
    --policy.dtype=bfloat16 \
    --policy.freeze_vision_encoder=false \
    --policy.train_expert_only=false \
    --steps=3000 \
    --policy.device=cuda \
    --batch_size=32
```

### 训练参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `pretrained_path` | `lerobot/pi05_base` | 预训练模型路径 |
| `compile_model` | `true` | 编译模型以加速训练 |
| `gradient_checkpointing` | `true` | 使用梯度检查点节省显存 |
| `dtype` | `bfloat16` | 数据类型（bfloat16/float16/float32） |
| `freeze_vision_encoder` | `false` | 是否冻结视觉编码器 |
| `train_expert_only` | `false` | 是否只训练专家层 |
| `batch_size` | `32` | 批次大小（根据 GPU 显存调整） |
| `steps` | `3000` | 训练步数 |

### 预训练模型选项

- **`lerobot/pi05_base`**: 基础模型（推荐用于一般任务）
- **`lerobot/pi05_libero`**: 在 Libero 数据集上训练的模型

### 显存优化选项

如果 GPU 显存不足，可以使用以下选项：

```bash
# 选项1: 冻结视觉编码器
--freeze_vision_encoder

# 选项2: 只训练专家层
--train_expert_only

# 选项3: 减小批次大小
--batch_size=16  # 或更小

# 选项4: 使用 float16 而不是 bfloat16
--dtype=float16
```

### 数据集准备

确保数据集已转换为 LeRobotDataset 格式，并且包含 `quantiles` 统计信息。如果数据集没有 `quantiles`，可以转换：

```bash
python lerobot/src/lerobot/datasets/v30/augment_dataset_quantile_stats.py \
    --repo-id=your_dataset
```

或者训练时使用归一化映射：

```bash
--policy.normalization_mapping='{"ACTION": "MEAN_STD", "STATE": "MEAN_STD", "VISUAL": "IDENTITY"}'
```

## 🎯 评估模型

### 使用脚本评估

```bash
python my_scripts/eval_pi05.py \
    --policy_path=lerobot/pi05_base \
    --robot_type=so100_follower \
    --robot_port=/dev/ttyUSB0 \
    --robot_id=my_robot \
    --dataset.repo_id=YOUR_USERNAME/eval_results \
    --num_episodes=10 \
    --task_description="Pick up the block" \
    --device=cuda
```

### 使用 CLI 工具评估

```bash
lerobot-record \
    --robot.type=so100_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_robot \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --display_data=true \
    --dataset.repo_id=YOUR_USERNAME/eval_pi05 \
    --dataset.num_episodes=10 \
    --dataset.single_task="Your task description" \
    --control.policy.path=lerobot/pi05_base
```

### 使用本地训练的模型

```bash
# 使用本地 checkpoint
--control.policy.path=outputs/train/pi05/checkpoints/last/pretrained_model

# 或上传到 Hub 后使用
--control.policy.path=YOUR_USERNAME/your_pi05_model
```

## 📊 上传模型到 Hub

训练完成后，上传模型：

```bash
# 上传最新 checkpoint
huggingface-cli upload YOUR_USERNAME/your_pi05_model \
    outputs/train/pi05/checkpoints/last/pretrained_model

# 上传特定 checkpoint
CKPT=010000
huggingface-cli upload YOUR_USERNAME/your_pi05_model_${CKPT} \
    outputs/train/pi05/checkpoints/${CKPT}/pretrained_model
```

## 🔧 常见问题

### 1. 导入错误: `No module named 'lerobot.common.policies.pi05'`

**解决**:
```bash
cd lerobot
pip install -e ".[pi]"
```

### 2. CUDA 内存不足

**解决**:
- 减小 `batch_size`（如 `--batch_size=16`）
- 启用 `--freeze_vision_encoder`
- 启用 `--train_expert_only`
- 使用 `--dtype=float16`

### 3. 无法访问预训练模型

**解决**:
```bash
huggingface-cli login --token YOUR_TOKEN
```

### 4. 训练速度慢

**解决**:
- 确保 `--compile_model=true`
- 检查 CUDA 是否可用
- 使用 `bfloat16` 而不是 `float32`

### 5. 数据集格式问题

**解决**:
- 确保数据集是 LeRobotDataset 格式
- 检查数据集是否包含 `quantiles` 统计信息
- 使用归一化映射参数

## 📚 参考资源

- [Pi 0.5 官方文档](https://huggingface.co/docs/lerobot/pi05)
- [Physical Intelligence 博客](https://www.physicalintelligence.company/blog/pi05)
- [OpenPI 仓库](https://github.com/Physical-Intelligence/openpi)
- [LeRobot 完整文档](https://huggingface.co/docs/lerobot)

## 🎯 下一步

1. ✅ 完成环境配置和验证
2. 📹 准备或使用现有数据集
3. 🎓 训练 Pi 0.5 模型
4. 🎯 评估模型性能
5. 🚀 部署到真实硬件
