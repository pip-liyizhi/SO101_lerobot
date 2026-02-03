# Pi 0.5 LoRA 训练指南

## ✅ 安装完成状态

- ✓ PEFT 库已安装 (版本: 0.18.1)
- ✓ LeRobot 已安装
- ✓ Pi 0.5 LoRA 支持已添加到代码
- ✓ 训练脚本已准备就绪

## 🚀 快速开始

### 方法 1: 使用 Python 脚本（推荐）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 检查依赖
python ../my_scripts/train_pi05_lora.py --check_only

# 开始训练（替换为你的数据集）
python ../my_scripts/train_pi05_lora.py \
    --dataset.repo_id=your_dataset_repo_id \
    --output_dir=outputs/train/pi05_lora \
    --job_name=my_pi05_lora_training
```

### 方法 2: 使用 Bash 脚本

```bash
cd /home/leaprobotics002/project
./my_scripts/train_pi05_lora.sh your_dataset_repo_id
```

### 方法 3: 直接使用 lerobot-train 命令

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

### 最小显存配置（~8-10GB）

```bash
--policy.lora_rank=128
--policy.lora_alpha=256
--policy.lora_dropout=0.05
--policy.gradient_checkpointing=true
--policy.dtype=bfloat16
--batch_size=1
--gradient_accumulation_steps=16
```

### 中等显存配置（~10-12GB）

```bash
--policy.lora_rank=128
--policy.lora_alpha=256
--policy.lora_dropout=0.05
--policy.gradient_checkpointing=true
--policy.dtype=bfloat16
--batch_size=2
--gradient_accumulation_steps=8
```

## 🔧 参数说明

### LoRA 参数

- `--policy.lora_rank`: LoRA 秩，控制适配器参数量
  - 推荐值: 64-128（显存充足可用 256）
  - 越大参数量越多，显存占用越高

- `--policy.lora_alpha`: LoRA 缩放因子
  - 推荐值: `lora_rank * 2`（如 rank=128, alpha=256）
  - 控制 LoRA 适配器的影响强度

- `--policy.lora_dropout`: LoRA dropout 率
  - 推荐值: 0.05-0.1
  - 防止过拟合

### 训练参数

- `--batch_size`: 批次大小
  - 16GB 显存推荐: 1-2
  - 如果 OOM，降低到 1

- `--gradient_accumulation_steps`: 梯度累积步数
  - 有效批次大小 = batch_size × gradient_accumulation_steps
  - 推荐: 16-32（batch_size=1 时）

- `--steps`: 训练步数
  - 推荐: 3000-10000（根据数据集大小调整）

### 优化参数

- `--policy.gradient_checkpointing`: 梯度检查点
  - 推荐: `true`（节省 50%+ 显存）

- `--policy.dtype`: 数据类型
  - 推荐: `bfloat16`（RTX 5080 支持良好）

## 📈 监控训练

### 使用 nvidia-smi 监控显存

```bash
watch -n 1 nvidia-smi
```

### 正常显存占用

- LoRA (r=128), BS=1, BF16, GC: ~8-10GB
- LoRA (r=128), BS=2, BF16, GC: ~10-12GB

### 如果显存不足

1. 降低 `batch_size` 到 1
2. 增加 `gradient_accumulation_steps`
3. 降低 `lora_rank` 到 64
4. 确保 `gradient_checkpointing=true`

## 🐛 常见问题

### 1. PEFT 库未安装

```bash
pip install peft
```

### 2. CUDA out of memory

- 降低 `batch_size` 到 1
- 增加 `gradient_accumulation_steps`
- 确保 `gradient_checkpointing=true`
- 降低 `lora_rank`

### 3. 模型加载失败

- 检查 `--policy.pretrained_path` 是否正确
- 确保网络连接正常（需要从 Hugging Face 下载）

### 4. 训练速度慢

- 这是正常的，LoRA + Gradient Checkpointing 会降低速度
- 可以尝试关闭 `gradient_checkpointing`（但会增加显存）

## 📝 训练后的模型

训练完成后，模型会保存在 `output_dir` 中：

- `config.json`: 模型配置
- `adapter_config.json`: LoRA 适配器配置
- `adapter_model.safetensors`: LoRA 适配器权重

**注意**: 推理时需要同时加载 base 模型和 adapter 权重。

## 🔗 相关文件

- 训练脚本: `my_scripts/train_pi05_lora.py`
- Bash 脚本: `my_scripts/train_pi05_lora.sh`
- 配置测试: `my_scripts/test_pi05_lora_config.py`

## 📚 参考

- LeRobot 文档: https://huggingface.co/docs/lerobot
- PEFT 文档: https://huggingface.co/docs/peft
- OpenPI 仓库: https://github.com/Physical-Intelligence/openpi
