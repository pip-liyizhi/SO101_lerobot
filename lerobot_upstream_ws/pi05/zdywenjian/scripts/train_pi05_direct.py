#!/usr/bin/env python3
"""
直接使用 Python API 启动 Pi 0.5 LoRA 训练
使用正确的参数格式
"""

import sys
import os
from pathlib import Path

# 设置路径
sys.path.insert(0, '/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/教程与副本/lerobot-main/src')

print("=" * 60)
print("Pi 0.5 LoRA 多数据集训练（直接 Python API）")
print("=" * 60)
print()

# 训练参数（使用正确的点号分隔格式）
train_args = [
    '--dataset.repo_id=seeedstudio123/task pi0.5/my_dataset_merged',
    '--policy.type=pi05',
    '--policy.pretrained_path=pi05/base',
    '--policy.repo_id=local_pi05_lora_multi',
    '--output_dir=pi05/outputs/pi05_lora_multi_datasets',
    '--job_name=pi05_lora_multi',
    '--policy.lora_rank=16',
    '--policy.lora_alpha=32',
    '--policy.lora_dropout=0.05',
    '--policy.gradient_checkpointing=true',
    '--policy.dtype=bfloat16',
    '--policy.device=cuda',
    '--batch_size=4',
    '--steps=20000',
    '--optimizer.lr=1e-4',
    '--scheduler.num_warmup_steps=500',
    '--scheduler.num_decay_steps=20000',
    '--policy.load_in_4bit=true',
    '--policy.bnb_4bit_compute_dtype=bfloat16',
    '--policy.bnb_4bit_quant_type=nf4',
    '--policy.bnb_4bit_use_double_quant=true',
    '--dataset.video_backend=pyav',
    '--eval.n_episodes=5',
    '--save_freq=2000',
    '--log_every=100',
]

print("训练参数:")
for arg in train_args:
    print(f"  {arg}")
print()

# 修改 sys.argv 以模拟命令行参数
sys.argv = ['train_pi05_direct.py'] + train_args

try:
    from lerobot.scripts.lerobot_train import main
    
    print("开始训练...")
    print("=" * 60)
    main()
    
except Exception as e:
    print(f"训练失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

