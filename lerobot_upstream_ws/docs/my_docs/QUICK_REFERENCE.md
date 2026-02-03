# LeRobot 快速参考

基于 [官方文档](https://huggingface.co/docs/lerobot/il_robots) 的快速命令参考。

## 🚀 环境安装

```bash
cd lerobot
./setup_env.sh
source venv/bin/activate
```

## 🔐 配置服务

### Hugging Face Hub
```bash
# 获取 token: https://huggingface.co/settings/tokens
huggingface-cli login --token YOUR_TOKEN
export HF_USER=$(huggingface-cli whoami | head -n 1)
```

### Wandb（可选）
```bash
wandb login
```

## 📹 遥操作机器人

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_robot \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyUSB1 \
    --teleop.id=my_leader
```

## 🎥 录制数据集

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_robot \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyUSB1 \
    --teleop.id=my_leader \
    --dataset.repo_id=${HF_USER}/my_dataset \
    --dataset.num_episodes=50 \
    --dataset.single_task="Pick up the block"
```

## 🎓 训练模型

### ACT
```bash
lerobot-train \
    --dataset.repo_id=${HF_USER}/my_dataset \
    --policy.type=act \
    --output_dir=outputs/train/act \
    --policy.device=cuda \
    --wandb.enable=true
```

### Pi 0.5
```bash
lerobot-train \
    --dataset.repo_id=${HF_USER}/my_dataset \
    --policy.type=pi05 \
    --policy.pretrained_path=lerobot/pi05_base \
    --output_dir=outputs/train/pi05 \
    --policy.device=cuda \
    --policy.dtype=bfloat16 \
    --wandb.enable=true
```

## 🎯 评估模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_robot \
    --control.policy.path=${HF_USER}/my_policy \
    --dataset.repo_id=${HF_USER}/eval_results \
    --dataset.num_episodes=10 \
    --dataset.single_task="Pick up the block"
```

## 🔄 回放数据集

```bash
lerobot-replay \
    --dataset.repo_id=${HF_USER}/my_dataset \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_robot \
    --episode_idx=0
```

## 📊 上传模型到 Hub

```bash
huggingface-cli upload ${HF_USER}/my_policy \
    outputs/train/act/checkpoints/last/pretrained_model
```

## 🔍 常用检查命令

```bash
# 检查环境
lerobot-info

# 检查 Hugging Face 登录
huggingface-cli whoami

# 检查 Wandb 状态
wandb status

# 检查 CUDA
python3 -c "import torch; print(torch.cuda.is_available())"
```

## 📚 更多资源

- [完整文档](https://huggingface.co/docs/lerobot)
- [模仿学习教程](https://huggingface.co/docs/lerobot/il_robots)
- [Discord 社区](https://discord.com/invite/s3KuuzsPFb)
