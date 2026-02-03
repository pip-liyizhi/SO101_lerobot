# 快速开始指南

这是 LeRobot 环境搭建和模型部署的快速参考指南。

## 📦 第一步：安装环境

```bash
# 进入 lerobot 目录
cd lerobot

# 运行自动安装脚本
chmod +x setup_env.sh
./setup_env.sh
```

安装完成后，激活虚拟环境：
```bash
source venv/bin/activate
```

## 🚀 第二步：验证安装

```bash
# 快速验证环境（在 lerobot 目录下）
chmod +x scripts/quick_start.sh
./scripts/quick_start.sh
```

## 📚 第三步：准备数据集

你可以使用 Hugging Face Hub 上的现有数据集，或上传自己的数据集：

```python
from lerobot.datasets.lerobot_dataset import LeRobotDataset

# 使用现有数据集
dataset = LeRobotDataset("lerobot/aloha_mobile_cabinet")

# 或上传自己的数据集
# dataset.push_to_hub("your-username/your-dataset")
```

## 🎯 第四步：训练模型

### 训练 ACT 模型

```bash
# 在 lerobot 目录下
python my_scripts/train_act.py \
    --dataset.repo_id lerobot/aloha_mobile_cabinet \
    --output_dir outputs/train/act \
    --device cuda \
    --batch_size 8 \
    --wandb.enable
```

### 训练 Pi 0.5 模型

```bash
# 在 lerobot 目录下
python my_scripts/train_pi05.py \
    --dataset.repo_id your_dataset \
    --pretrained_path lerobot/pi05_base \
    --output_dir outputs/train/pi05 \
    --device cuda \
    --batch_size 32 \
    --steps 3000 \
    --dtype bfloat16 \
    --compile_model \
    --wandb.enable
```

## 🔧 第五步：部署到硬件

**重要：** 在部署之前，你需要在 `scripts/deploy_model.py` 中实现你的机器人连接逻辑。

```python
# 在 deploy_model.py 中替换 MockRobot 为真实的机器人类
from lerobot.robots.your_robot import YourRobot

robot = YourRobot(config=...)
robot.connect()
```

然后运行部署脚本：

```bash
python my_scripts/deploy_model.py \
    --policy_path outputs/train/act/checkpoint-100000 \
    --policy_type act \
    --robot_type your_robot \
    --device cuda \
    --frequency 10.0 \
    --enable_action_smoothing
```

## 📊 第六步：评估模型

```bash
python my_scripts/eval_model.py \
    --policy_path outputs/train/act/checkpoint-100000 \
    --env_type libero \
    --env_task libero_object \
    --n_episodes 10
```

## 🔍 常见问题

### Q: 如何集成我的自定义硬件？

A: 参考 `README.md` 中的"配置自定义硬件"部分，实现 `Robot` 接口。

### Q: 显存不足怎么办？

A: 
- 减小 `batch_size`
- 使用 `--freeze_vision_encoder`（仅 Pi 0.5）
- 使用 `--gradient_checkpointing`
- 使用更小的数据类型（`bfloat16` 或 `float16`）

### Q: 如何上传模型到 Hugging Face Hub？

A: 
```python
from lerobot.common.policies.act.modeling_act import ACTPolicy

policy = ACTPolicy.load_from_checkpoint("outputs/train/act/checkpoint-100000")
policy.save_pretrained("your-username/your-model")
```

## 📖 更多资源

- 详细文档：查看 `README.md`
- LeRobot 官方文档：https://huggingface.co/docs/lerobot
- GitHub 仓库：https://github.com/huggingface/lerobot
