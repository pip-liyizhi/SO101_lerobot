# Pi 0.5 LoRA 多数据集训练指南

## ✅ 数据集已合并

9 个数据集已成功合并：
- **总 episodes**: 187
- **总 frames**: 62,368
- **合并后路径**: `/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/task pi0.5/my_dataset_merged`

## 🚀 开始训练

### 方式 1: 使用 Shell 脚本（推荐）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/train_pi05_lora_multi_datasets.sh
```

### 方式 2: 使用 Python 脚本（更灵活）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python3 my_scripts/train_pi05_lora_multi_datasets.py \
    --pretrained_path pi05/base \
    --output_dir pi05/outputs/pi05_lora_multi_datasets \
    --job_name pi05_lora_multi \
    --lora_rank 16 \
    --lora_alpha 32 \
    --batch_size 4 \
    --steps 10000 \
    --optimizer_lr 1e-4
```

## 📊 新训练参数（相比之前）

| 参数 | 之前 | 现在 | 说明 |
|------|------|------|------|
| LoRA rank | 8 | **16** | 提高模型容量 |
| LoRA alpha | 16 | **32** | 提高 LoRA 影响 |
| Batch size | 2 | **4** | 提高训练稳定性 |
| 训练步数 | 5000 | **10000** | 更多训练 |
| 学习率 | - | **1e-4** | 更高的学习率 |
| Warmup steps | - | **500** | 更长的 warmup |

## ⚠️ 重要提示

1. **确保 LoRA B 权重被正确训练**：
   - 训练后检查 checkpoint 中的 LoRA B 权重是否有非零值
   - 如果 LoRA B 权重全为零，说明训练有问题

2. **监控训练过程**：
   - 查看训练损失是否下降
   - 检查 GPU 使用情况
   - 确认 checkpoint 正常保存

3. **训练时间**：
   - 预计训练时间：根据 GPU 性能，可能需要数小时
   - 每 1000 步会保存一个 checkpoint

## 📁 输出目录

训练完成后，模型会保存在：
```
pi05/outputs/pi05_lora_multi_datasets/checkpoints/
```

## 🔍 验证训练结果

训练完成后，检查 LoRA 权重：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python3 << 'PYTHON'
from pathlib import Path
from safetensors import safe_open
import torch

checkpoint_path = Path("pi05/outputs/pi05_lora_multi_datasets/checkpoints/010000/pretrained_model/model.safetensors")
if checkpoint_path.exists():
    with safe_open(str(checkpoint_path), framework="pt", device="cpu") as f:
        keys = list(f.keys())
        lora_b_keys = [k for k in keys if 'lora_B' in k]
        
        if lora_b_keys:
            # 检查第一个 LoRA B 权重
            first_lora_b = f.get_tensor(lora_b_keys[0])
            non_zero = (first_lora_b != 0).sum().item()
            print(f"LoRA B 权重检查: {lora_b_keys[0]}")
            print(f"  非零元素: {non_zero}/{first_lora_b.numel()}")
            print(f"  最大值: {first_lora_b.abs().max().item():.6f}")
            
            if non_zero > 0:
                print("✓ LoRA B 权重有非零值，训练成功！")
            else:
                print("✗ LoRA B 权重全为零，训练有问题！")
        else:
            print("未找到 LoRA B 权重")
else:
    print(f"Checkpoint 不存在: {checkpoint_path}")
PYTHON
```

