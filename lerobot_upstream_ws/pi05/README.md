# Pi 0.5 模型目录

本目录包含所有 Pi 0.5 相关的模型文件。

## 目录结构

```
pi05/
├── base/                    # 预训练基础模型（从 lerobot/pi05_base 复制）
│   ├── config.json
│   ├── model.safetensors
│   ├── policy_preprocessor.json
│   └── policy_postprocessor.json
│
└── outputs/                 # 训练输出模型
    ├── pi05_lora_merged/    # LoRA 微调模型 v1
    ├── pi05_lora_merged_v2/ # LoRA 微调模型 v2（当前使用）
    └── pi05_lora_tomato/    # 其他任务模型
```

## 路径说明

- **预训练模型**: `pi05/base/`
- **当前推理模型**: `pi05/outputs/pi05_lora_merged_v2/checkpoints/005000/pretrained_model/`
- **训练输出**: `pi05/outputs/`

## 迁移说明

所有 Pi 0.5 相关文件已从以下位置迁移：
- `lerobot/pi05_base` → `pi05/base` (复制)
- `models/pi05_base` → `pi05/base` (复制)
- `act/output/pi05_lora_*` → `pi05/outputs/pi05_lora_*` (移动)
- `outputs/train/pi05_lora_tomato` → `pi05/outputs/pi05_lora_tomato` (移动)

所有相关脚本和配置文件已更新为新路径。
