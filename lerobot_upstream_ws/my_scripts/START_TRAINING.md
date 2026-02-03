# Pi 0.5 LoRA 多数据集训练命令

## 方式 1: 直接运行命令（推荐）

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

## 方式 2: 使用脚本

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/train_pi05_final.sh
```

## 方式 3: 后台运行（推荐用于长时间训练）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 启动训练（后台运行）
nohup bash my_scripts/train_pi05_final.sh > pi05/outputs/pi05_lora_multi_datasets/logs/training_$(date +%Y%m%d_%H%M%S).log 2>&1 &

# 保存 PID
echo $! > pi05/outputs/pi05_lora_multi_datasets/logs/training.pid

# 监控训练
tail -f pi05/outputs/pi05_lora_multi_datasets/logs/training_*.log
```

## 训练参数说明

- **数据集**: 合并后的9个数据集（187 episodes, 62,368 frames）
- **LoRA rank**: 16（提高模型容量）
- **训练步数**: 20,000（多训练一些轮次）
- **Batch size**: 4
- **学习率**: 1e-4
- **保存频率**: 每 2000 步保存一次

## 监控训练

```bash
# 查看日志
tail -f pi05/outputs/pi05_lora_multi_datasets/logs/training_*.log

# 检查进程
ps aux | grep lerobot_train

# 检查 GPU
nvidia-smi

# 检查 checkpoint
ls -lh pi05/outputs/pi05_lora_multi_datasets/checkpoints/
```

