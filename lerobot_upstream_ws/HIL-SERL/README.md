# HIL-SERL 配置与使用指南

## 目录结构

```
HIL-SERL/
├── configs/              # 配置文件
│   ├── env_config_record.json      # 环境配置（录制模式）
│   └── train_config_hilserl.json   # 训练配置
├── scripts/              # 脚本文件
│   ├── start_learner.sh            # 启动 Learner
│   ├── start_actor.sh              # 启动 Actor
│   ├── record_demo.sh              # 录制演示数据
│   └── find_joint_limits.sh        # 查找工作空间边界
├── outputs/             # 输出目录
│   ├── train/           # 训练输出
│   └── logs/             # 日志文件
├── datasets/             # 数据集目录
└── docs/                 # 文档
```

## 快速开始

### 1. 查找工作空间边界

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./HIL-SERL/scripts/find_joint_limits.sh
```

记录输出的最大/最小末端执行器位置，更新配置文件中的 `end_effector_bounds`。

### 2. 收集演示数据

```bash
./HIL-SERL/scripts/record_demo.sh
```

使用 Leader 臂控制 Follower 臂完成任务，按 `s` 标记成功。

### 3. 确定图像 ROI（可选）

```bash
python -m lerobot.rl.crop_dataset_roi --repo-id seeedstudio123/hilserl_demo
```

更新配置文件中的 `crop_params_dict`。

### 4. 开始训练

**终端 1 - Learner**：
```bash
./HIL-SERL/scripts/start_learner.sh
```

**终端 2 - Actor**：
```bash
./HIL-SERL/scripts/start_actor.sh
```

### 5. 人类干预

- 按 `Space` 键接管控制
- 再次按 `Space` 交还控制权
- 按 `s` 标记成功，`ESC` 标记失败

## 配置文件说明

### env_config_record.json

环境配置，用于录制演示数据：
- `mode`: "record" - 录制模式
- `num_episodes_to_record`: 15 - 录制回合数
- `terminate_on_success`: false - 不立即终止（收集更多成功样本）

### train_config_hilserl.json

训练配置，用于 Actor-Learner 训练：
- `policy.type`: "sac" - 使用 SAC 算法
- `online_steps`: 100000 - 在线训练步数
- `temperature_init`: 0.01 - 初始熵温度
- `policy_parameters_push_frequency`: 2 - 权重推送频率（秒）

## 注意事项

1. **工作空间边界**：必须根据实际任务设置合理的 `end_effector_bounds`
2. **图像裁剪**：建议裁剪到相关工作空间区域，排除背景干扰
3. **人类干预**：开始时允许探索，只在必要时快速干预
4. **监控训练**：使用 WandB 监控训练进度和干预率

## 故障排除

### 端口连接失败
```bash
sudo chmod 666 /dev/ttyACM*
```

### 摄像头连接失败
检查设备路径，增加 `warmup_s` 参数。

### 训练不稳定
- 降低 `temperature_init`
- 增加 `policy_parameters_push_frequency`
- 检查工作空间边界

## 按文档完整复现（四步流程）

若要从“环境配置 → 数据采集 → 奖励模型 → 在线 HIL-SERL 训练”完整走通，请按顺序阅读并执行：

- **[HIL-SERL 复现步骤](docs/HIL-SERL_复现步骤.md)**：环境与配置、正负样本采集、成功演示采集、奖励模型训练、Learner/Actor 启动及避坑说明。

涉及配置文件：

- `configs/env_config.json`：SO-100 + 手柄（gamepad）环境与采集。
- `configs/reward_classifier.json`：奖励模型训练。
- `configs/policy_train.json`：HIL-SERL 策略训练（Learner + Actor）。
- `configs/env_config_record.json`：SO101 + Leader 臂录制（可选）。

脚本：`scripts/record_reward_data.sh`、`record_demos.sh`、`train_reward_classifier.sh`、`start_learner_policy_train.sh`、`start_actor_policy_train.sh`。

## 参考文档

- 完整调研报告：`/home/leaprobotics002/project/HIL-SERL_复现调研报告.md`
- 快速开始指南：`/home/leaprobotics002/project/HIL-SERL_快速开始指南.md`
- 官方教程：https://huggingface.co/docs/lerobot/en/hilserl
- 官方 HIL-SERL 文档：https://github.com/huggingface/lerobot/blob/main/docs/source/hilserl.mdx
