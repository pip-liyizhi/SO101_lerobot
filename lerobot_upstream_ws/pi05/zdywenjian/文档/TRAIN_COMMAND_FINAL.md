# Pi 0.5 LoRA 训练命令（最终版）

## ✅ 所有问题已修复

1. ✅ 输出目录冲突问题 - 已通过智能脚本解决
2. ✅ 数据集 features 字段缺失 - 已修复合并脚本

## 🚀 训练命令

### 方式 1: 智能脚本（推荐，自动处理目录冲突）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/train_pi05_smart.sh
```

### 方式 2: 带时间戳脚本（完全避免冲突）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/train_pi05_final.sh
```

### 方式 3: 直接命令

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
export PYTHONPATH="/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src:$PYTHONPATH"

python3 /home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src/lerobot/scripts/lerobot_train.py \
    --dataset.repo_id="seeedstudio123/task pi0.5/my_dataset_merged" \
    --policy.type=pi05 \
    --policy.pretrained_path=pi05/base \
    --policy.repo_id=local_pi05_lora_multi \
    --output_dir=pi05/outputs/pi05_lora_multi_datasets \
    --job_name=pi05_lora_multi \
    --peft.method_type=LORA \
    --peft.r=16 \
    --policy.gradient_checkpointing=true \
    --policy.dtype=bfloat16 \
    --policy.device=cuda \
    --batch_size=4 \
    --steps=20000 \
    --optimizer.lr=1e-4 \
    --scheduler.type=cosine_decay_with_warmup \
    --scheduler.peak_lr=1e-4 \
    --scheduler.decay_lr=1e-5 \
    --scheduler.num_warmup_steps=500 \
    --scheduler.num_decay_steps=20000 \
    --dataset.video_backend=pyav \
    --eval.n_episodes=50 \
    --eval.batch_size=5 \
    --save_freq=2000
```

## 📊 训练参数

- **数据集**: 合并后的9个数据集（187 episodes, 62,368 frames）
- **LoRA rank**: 16
- **训练步数**: 20,000
- **Batch size**: 4
- **学习率**: 1e-4
- **保存频率**: 每 2000 步

## 📝 注意事项

1. 如果遇到目录冲突，智能脚本会自动处理
2. 数据集已重新合并，包含完整的 features 字段
3. 训练时间较长，建议使用后台运行

