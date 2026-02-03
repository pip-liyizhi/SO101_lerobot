# ✅ Pi 0.5 LoRA 训练 - 安装完成

## 🎉 状态：已准备就绪

所有必要的组件已安装和配置完成，可以开始 Pi 0.5 LoRA 训练！

## ✅ 已完成的安装

1. **PEFT 库**: ✓ 已安装 (版本 0.18.1)
2. **LeRobot**: ✓ 已安装
3. **LoRA 支持**: ✓ 已添加到 Pi 0.5 代码
4. **训练脚本**: ✓ 已创建
5. **GPU 检查**: ✓ RTX 5080 (15.5 GB) 可用

## 🚀 快速启动训练

### 方法 1: 使用 Python 脚本（最简单）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 检查环境（可选）
python ../my_scripts/train_pi05_lora.py --check_only

# 开始训练（替换为你的数据集 ID）
python ../my_scripts/train_pi05_lora.py \
    --dataset.repo_id=your_dataset_repo_id \
    --output_dir=outputs/train/pi05_lora \
    --job_name=my_pi05_lora_training
```

### 方法 2: 使用 lerobot-train 命令

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

lerobot-train \
    --dataset.repo_id=your_dataset_repo_id \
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
    --output_dir=outputs/train/pi05_lora \
    --job_name=pi05_lora_training
```

## 📊 推荐配置（RTX 5080 16GB）

```bash
--policy.lora_rank=128          # LoRA 秩
--policy.lora_alpha=256         # LoRA 缩放因子
--policy.lora_dropout=0.05      # LoRA dropout
--policy.gradient_checkpointing=true  # 梯度检查点（节省显存）
--policy.dtype=bfloat16         # 数据类型
--batch_size=1                  # 批次大小
--gradient_accumulation_steps=16 # 梯度累积
```

**预期显存占用**: ~8-10GB

## 📁 相关文件

- **训练脚本**: `my_scripts/train_pi05_lora.py`
- **Bash 脚本**: `my_scripts/train_pi05_lora.sh`
- **配置测试**: `my_scripts/test_pi05_lora_config.py`
- **详细指南**: `my_scripts/PI05_LORA_TRAINING_GUIDE.md`

## 🔍 验证安装

运行以下命令验证一切正常：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
python ../my_scripts/train_pi05_lora.py --check_only
```

应该看到：
- ✓ PEFT 库已安装
- ✓ PyTorch 已安装
- ✓ CUDA 可用
- ✓ lerobot-train 命令可用

## 📝 下一步

1. 准备你的数据集（LeRobot 格式）
2. 运行训练脚本
3. 监控显存使用（`watch -n 1 nvidia-smi`）
4. 检查训练日志

## ⚠️ 注意事项

- **显存不足**: 如果 OOM，降低 `batch_size` 到 1 或降低 `lora_rank` 到 64
- **训练速度**: LoRA + Gradient Checkpointing 会降低速度，但节省显存
- **模型保存**: 训练后只保存 adapter 权重，推理时需要同时加载 base 模型

## 🎯 开始训练

准备好数据集后，运行：

```bash
python ../my_scripts/train_pi05_lora.py \
    --dataset.repo_id=your_dataset_repo_id
```

祝训练顺利！🚀
