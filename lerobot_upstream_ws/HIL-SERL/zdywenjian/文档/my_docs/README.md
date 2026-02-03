# LeRobot 环境搭建与模型部署

本项目提供了在 LeRobot 硬件上部署 **Pi 0.5** 和 **ACT** 模型的完整环境搭建和复现代码。

## 📋 目录结构

```
project/
├── lerobot/                 # LeRobot 项目文件夹
│   ├── lerobot/            # LeRobot 源代码（通过安装脚本克隆）
│   ├── scripts/            # 训练和部署脚本
│   │   ├── train_act.py        # ACT 模型训练脚本
│   │   ├── train_pi05.py       # Pi 0.5 模型训练脚本
│   │   ├── deploy_model.py     # 模型部署脚本
│   │   ├── eval_model.py       # 模型评估脚本
│   │   ├── quick_start.sh      # 快速验证脚本
│   │   └── config_example.yaml # 配置文件示例
│   ├── outputs/            # 训练输出目录（自动创建）
│   │   ├── train/
│   │   │   ├── act/
│   │   │   └── pi05/
│   ├── setup_env.sh        # 环境安装脚本
│   ├── requirements.txt    # Python 依赖
│   ├── README.md           # 本文件
│   └── QUICKSTART.md       # 快速开始指南
└── vla/                    # VLA 相关项目（独立文件夹）
```

## 🚀 快速开始

### 1. 环境安装

运行安装脚本自动搭建环境：

```bash
# 进入 lerobot 目录
cd lerobot

# 给脚本添加执行权限
chmod +x setup_env.sh

# 运行安装脚本
./setup_env.sh
```

脚本会自动：
- 创建 Python 虚拟环境
- 安装系统依赖（FFmpeg, cmake 等）
- 克隆 LeRobot 仓库
- 安装 LeRobot 及 Pi 0.5 支持
- 安装 PyTorch 和其他依赖

**手动安装方式：**

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装 LeRobot（包含 Pi 支持）
pip install -e "lerobot[pi]"

# 或直接从 PyPI 安装
pip install lerobot[pi]

# 安装 PyTorch（根据你的 CUDA 版本选择）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 2. 训练 ACT 模型

使用训练脚本训练 ACT 模型：

```bash
# 激活环境
source venv/bin/activate

# 进入 lerobot 目录
cd lerobot

# 训练 ACT 模型
python my_scripts/train_act.py \
    --dataset.repo_id lerobot/aloha_mobile_cabinet \
    --output_dir outputs/train/act \
    --job_name act_training \
    --device cuda \
    --batch_size 8 \
    --num_epochs 100 \
    --wandb.enable
```

或使用 LeRobot CLI：

```bash
lerobot-train \
    --dataset.repo_id lerobot/aloha_mobile_cabinet \
    --policy.type act \
    --output_dir outputs/train/act \
    --policy.device cuda \
    --wandb.enable true
```

### 3. 训练 Pi 0.5 模型

训练或微调 Pi 0.5 模型：

```bash
python my_scripts/train_pi05.py \
    --dataset.repo_id your_dataset \
    --pretrained_path lerobot/pi05_base \
    --output_dir outputs/train/pi05 \
    --device cuda \
    --batch_size 32 \
    --steps 3000 \
    --dtype bfloat16 \
    --compile_model \
    --gradient_checkpointing \
    --wandb.enable
```

**重要参数说明：**
- `--freeze_vision_encoder`: 冻结视觉编码器以节省显存
- `--train_expert_only`: 只训练专家层（适用于低资源场景）
- `--dtype bfloat16`: 使用半精度以节省显存（需要支持 bfloat16 的 GPU）

### 4. 部署模型到硬件

部署训练好的模型到真实硬件：

```bash
python my_scripts/deploy_model.py \
    --policy_path outputs/train/act/checkpoint-100000 \
    --policy_type act \
    --robot_type your_robot \
    --device cuda \
    --frequency 10.0 \
    --enable_action_smoothing \
    --action_smoothing_alpha 0.5
```

**注意：** 你需要在 `deploy_model.py` 中实现真实的机器人连接逻辑。

## 🔧 配置自定义硬件

LeRobot 支持自定义硬件接入。你需要：

1. **实现 Robot 接口**

创建 `lerobot_robot_myrobot/` 目录结构：

```
lerobot_robot_myrobot/
├── __init__.py
├── config.py      # 机器人配置
└── robot.py       # 机器人实现
```

2. **实现核心方法**

```python
from lerobot.common.robots import Robot

class MyRobot(Robot):
    def connect(self):
        # 连接硬件
        pass
    
    def get_observation(self):
        # 返回观察字典
        # 必须包含: image, state 等键
        return {
            "image": camera_image,
            "state": joint_positions
        }
    
    def send_action(self, action):
        # 发送动作到硬件
        pass
    
    def calibrate(self):
        # 校准机器人（可选）
        pass
```

参考 [LeRobot 硬件集成文档](https://huggingface.co/docs/lerobot/en/integrate_hardware) 了解更多细节。

## 📊 数据集准备

LeRobot 使用 **LeRobotDataset** 格式，存储在 Hugging Face Hub 上。

### 上传数据集到 Hugging Face Hub

```python
from lerobot.datasets.lerobot_dataset import LeRobotDataset

# 从本地创建数据集
dataset = LeRobotDataset.from_local(
    video_dir="path/to/videos",
    parquet_path="path/to/data.parquet"
)

# 上传到 Hub
dataset.push_to_hub("your-username/your-dataset")
```

### 使用现有数据集

```python
from lerobot.datasets.lerobot_dataset import LeRobotDataset

# 从 Hub 加载
dataset = LeRobotDataset("lerobot/aloha_mobile_cabinet")
```

## 🎯 模型类型说明

### ACT (Action Chunking Transformer)
- **适用场景**: 模仿学习，需要动作序列的机器人任务
- **特点**: Transformer 架构，动作分块（chunking）
- **资源需求**: 中等（需要 GPU，但不需要超大显存）

### Pi 0.5
- **适用场景**: 视觉-语言-动作（VLA）任务，支持自然语言指令
- **特点**: 大规模预训练模型，支持多种模态
- **资源需求**: 高（建议 16GB+ GPU 显存）
- **优化建议**: 
  - 使用 `--freeze_vision_encoder` 冻结视觉编码器
  - 使用 `bfloat16` 精度
  - 启用梯度检查点

## 🔍 故障排查

### 1. FFmpeg 问题

如果遇到 FFmpeg 相关错误：

```bash
# 通过 conda 安装（推荐）
conda install -c conda-forge ffmpeg=6.1.1

# 或从源码编译（如果需要 libsvtav1 编码器）
```

### 2. CUDA 问题

检查 CUDA 是否可用：

```python
import torch
print(torch.cuda.is_available())
print(torch.version.cuda)
```

如果不可用，安装对应版本的 PyTorch。

### 3. 显存不足

对于 Pi 0.5：
- 减小 `batch_size`
- 使用 `--freeze_vision_encoder`
- 使用 `--gradient_checkpointing`
- 使用更小的数据类型（`bfloat16` 或 `float16`）

### 4. 模型加载失败

确保模型路径正确：
- 本地路径：`/path/to/checkpoint-100000`
- Hugging Face Hub：`your-username/your-model`

## 📚 参考资源

- [LeRobot 官方文档](https://huggingface.co/docs/lerobot)
- [LeRobot GitHub](https://github.com/huggingface/lerobot)
- [Pi 0.5 文档](https://huggingface.co/docs/lerobot/pi05)
- [ACT 文档](https://huggingface.co/docs/lerobot/policy_act_readme)
- [硬件集成指南](https://huggingface.co/docs/lerobot/en/integrate_hardware)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📝 许可证

本项目遵循 LeRobot 的 Apache-2.0 许可证。
