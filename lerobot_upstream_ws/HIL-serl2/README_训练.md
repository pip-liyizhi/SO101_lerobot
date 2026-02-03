# HIL-SERL 训练 - 完整指南

## 📋 项目信息

- **任务**：将番茄放到蓝色杯子里
- **数据集**：9个数据集合并（62,368 帧，187 回合）
- **模型**：SAC (Soft Actor-Critic)
- **配置目录**：`HIL-serl2/`

## 🚀 快速开始

### 1. 启动 Learner（终端1）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
./HIL-serl2/scripts/start_learner.sh
```

### 2. 启动 Actor（终端2）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
./HIL-serl2/scripts/start_actor.sh
```

### 3. 人类干预

- **Space**：接管/交还控制
- **s**：标记成功
- **ESC**：标记失败

## 📁 文件结构

```
HIL-serl2/
├── configs/
│   └── train_config_hilserl.json    # 训练配置
├── scripts/
│   ├── start_learner.sh             # 启动 Learner
│   ├── start_actor.sh               # 启动 Actor
│   ├── run_learner.py               # Learner Python 包装
│   └── run_actor.py                 # Actor Python 包装
└── outputs/train/                   # 训练输出
```

## ✅ 配置验证

所有配置已验证通过：
- ✅ 策略配置（SAC）
- ✅ 环境配置（gym_manipulator）
- ✅ 机器人配置（SO101 Follower + Leader）
- ✅ 摄像头配置（3个摄像头）
- ✅ 数据集配置（9个数据集合并）

## 📊 训练参数

- **训练步数**：100,000 步
- **批次大小**：256
- **学习率**：0.0003（Actor/Critic）
- **温度初始化**：0.01
- **缓冲区**：100,000（在线 + 离线）

---

**状态**：✓ 可以开始训练
