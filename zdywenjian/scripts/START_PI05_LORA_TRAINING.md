# 🚀 开始 Pi 0.5 LoRA 训练

## ✅ 准备工作已完成

1. **PEFT 库**: ✓ 已安装 (0.18.1)
2. **LoRA 支持**: ✓ 已添加到 LeRobot Pi 0.5
3. **数据集修复**: ✓ 所有 9 个数据集已修复并通过验证
4. **训练脚本**: ✓ 已准备就绪

## 📊 数据集状态

所有 9 个数据集（my_dataset_round_001 到 009）已修复：

- ✓ 特征定义已更新（符合 Pi 0.5 要求）
- ✓ 视频目录已重命名
- ✓ State 和 Action 已填充到 32 维
- ✓ 所有数据集验证通过

**任务**: 将红色的小番茄放到旁边的蓝色杯子中

## 🎯 开始训练

### 方法 1: 使用单个数据集（推荐先测试）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 使用第一个数据集
./my_scripts/train_pi05_lora_with_datasets.sh my_dataset_round_001
```

### 方法 2: 使用 Python 脚本

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python ../my_scripts/train_pi05_lora.py \
    --dataset.root="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_001" \
    --output_dir=outputs/train/pi05_lora_tomato \
    --job_name=pi05_lora_tomato_task \
    --dataset.single_task="将红色的小番茄放到旁边的蓝色杯子中"
```

### 方法 3: 直接使用 lerobot-train

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

lerobot-train \
    --dataset.root="/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_round_001" \
    --policy.type=pi05 \
    --policy.pretrained_path=lerobot/pi05_base \
    --policy.lora_rank=128 \
    --policy.lora_alpha=256 \
    --policy.lora_dropout=0.05 \
    --policy.gradient_checkpointing=true \
    --policy.dtype=bfloat16 \
    --policy.device=cuda \
    --batch_size=1 \
    --gradient_accumulation_steps=16 \
    --steps=3000 \
    --dataset.single_task="将红色的小番茄放到旁边的蓝色杯子中" \
    --output_dir=outputs/train/pi05_lora_tomato \
    --job_name=pi05_lora_tomato_task \
    --wandb.enable=false
```

## 📈 监控训练

### 监控显存

```bash
watch -n 1 nvidia-smi
```

**预期显存占用**: ~8-10GB（LoRA r=128, BS=1, BF16, GC）

### 监控训练日志

训练日志会显示在终端，包括：
- 训练步数
- 损失值
- 学习率
- 其他训练指标

## 📝 数据集路径

所有数据集位于：
```
/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/
├── my_dataset_round_001  ✓ 已修复
├── my_dataset_round_002  ✓ 已修复
├── my_dataset_round_003  ✓ 已修复
├── my_dataset_round_004  ✓ 已修复
├── my_dataset_round_005  ✓ 已修复
├── my_dataset_round_006  ✓ 已修复
├── my_dataset_round_007  ✓ 已修复
├── my_dataset_round_008  ✓ 已修复
└── my_dataset_round_009  ✓ 已修复
```

## 🔧 如果遇到问题

### 1. 显存不足 (OOM)

- 降低 `batch_size` 到 1
- 增加 `gradient_accumulation_steps` 到 32
- 降低 `lora_rank` 到 64

### 2. 数据集加载失败

运行验证脚本：
```bash
python my_scripts/verify_pi05_dataset.py "/path/to/dataset"
```

### 3. 训练速度慢

这是正常的，LoRA + Gradient Checkpointing 会降低速度以节省显存。

## 🎉 准备就绪

所有组件已准备就绪，可以开始训练！

运行上面的命令即可开始 Pi 0.5 LoRA 训练。
