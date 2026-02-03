# HIL-SERL 在 LeRobot 项目下的复现调研报告

## 一、HIL-SERL 概述

### 1.1 什么是 HIL-SERL

**HIL-SERL** (Human-in-the-Loop Sample-Efficient Reinforcement Learning) 是一种结合人类演示、在线学习和人类干预的样本高效强化学习算法。该方法的三个核心要素：

1. **离线演示与奖励分类器**：少量人类遥操作回合 + 基于视觉的成功检测器，为策略提供有形的起点
2. **在线 Actor-Learner 循环与人类干预**：分布式 Soft Actor-Critic (SAC) 学习器更新策略，Actor 在真实机器人上探索；人类可随时介入纠正危险或无效行为
3. **安全与效率工具**：关节/末端执行器边界、ROI 裁剪预处理和 WandB 监控

### 1.2 性能特点

- **训练时间**：1-2.5 小时即可达到接近完美的成功率
- **成功率提升**：相比模仿学习基线平均提升 2 倍
- **执行速度**：比基线快 1.8 倍
- **适用任务**：动态操作、精密装配、双臂协调等灵巧操作任务

### 1.3 论文与资源

- **论文**：Precise and Dexterous Robotic Manipulation via Human-in-the-Loop Reinforcement Learning (Luo et al., 2024)
- **官方文档**：https://huggingface.co/docs/lerobot/en/hilserl
- **GitHub 仓库**：https://github.com/rail-berkeley/hil-serl

---

## 二、技术架构

### 2.1 系统架构

HIL-SERL 采用 **分布式 Actor-Learner 架构**：

```
┌─────────────┐         gRPC          ┌─────────────┐
│   Actor     │ ◄──────────────────► │   Learner   │
│  (机器人)    │   策略参数同步        │  (训练)      │
└─────────────┘                      └─────────────┘
     │                                      │
     │ 执行策略                              │ 梯度更新
     │ 收集经验                              │ 更新策略
     ▼                                      ▼
┌─────────────┐                      ┌─────────────┐
│  环境交互    │                      │  经验回放    │
│  人类干预    │                      │  缓冲区      │
└─────────────┘                      └─────────────┘
```

### 2.2 处理器管道架构

#### 环境处理器管道 (env_processor)
1. `VanillaObservationProcessorStep` - 标准化观察
2. `JointVelocityProcessorStep` (可选) - 添加关节速度
3. `MotorCurrentProcessorStep` (可选) - 添加电机电流
4. `ForwardKinematicsJointsToEE` (可选) - 计算末端执行器位姿
5. `ImageCropResizeProcessorStep` (可选) - 裁剪和调整图像
6. `TimeLimitProcessorStep` (可选) - 强制回合时间限制
7. `GripperPenaltyProcessorStep` (可选) - 夹爪使用惩罚
8. `RewardClassifierProcessorStep` (可选) - 自动奖励检测
9. `AddBatchDimensionProcessorStep` - 添加批次维度
10. `DeviceProcessorStep` - 移动到指定设备

#### 动作处理器管道 (action_processor)
1. `AddTeleopActionAsComplimentaryDataStep` - 捕获遥操作动作
2. `AddTeleopEventsAsInfoStep` - 记录干预事件
3. `InterventionActionProcessorStep` - 处理人类干预
4. **逆运动学管道**（启用时）：
   - `MapDeltaActionToRobotActionStep` - 转换增量动作
   - `EEReferenceAndDelta` - 计算末端执行器参考和增量
   - `EEBoundsAndSafety` - 强制执行工作空间安全边界
   - `InverseKinematicsEEToJoints` - 转换为关节目标
   - `GripperVelocityToJoint` - 处理夹爪控制

### 2.3 核心算法：SAC (Soft Actor-Critic)

- **类型**：Off-policy 最大熵强化学习
- **特点**：同时学习策略和 Q 函数
- **优势**：样本效率高，适合真实机器人训练

---

## 三、复现流程

### 3.1 环境准备

#### 硬件要求
- ✅ **Nvidia GPU**（必需）
- ✅ **真实机器人**（SO101 Follower + Leader 臂）
- ✅ **游戏手柄**（推荐）或键盘
- ✅ **URDF 文件**（用于运动学包）

#### 软件安装

```bash
# 安装 LeRobot with HIL-SERL 支持
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
pip install -e ".[hilserl]"
```

### 3.2 完整工作流程

#### 阶段 1：确定工作空间边界

使用 `lerobot-find-joint-limits` 确定机器人末端执行器的安全操作边界：

```bash
lerobot-find-joint-limits \
  --robot.type=so101_follower \
  --robot.port=/dev/ttyACM0 \
  --robot.id=my_awesome_follower_arm \
  --teleop.type=so101_leader \
  --teleop.port=/dev/ttyACM1 \
  --teleop.id=my_awesome_leader_arm
```

**输出示例**：
```
Max ee position [0.2417 0.2012 0.1027]
Min ee position [0.1663 -0.0823 0.0336]
```

#### 阶段 2：收集演示数据

创建配置文件 `env_config.json`：

```json
{
  "env": {
    "type": "gym_manipulator",
    "name": "real_robot",
    "fps": 10,
    "processor": {
      "control_mode": "leader",
      "observation": {
        "display_cameras": false
      },
      "image_preprocessing": {
        "crop_params_dict": {},
        "resize_size": [128, 128]
      },
      "gripper": {
        "use_gripper": true,
        "gripper_penalty": 0.0
      },
      "reset": {
        "reset_time_s": 5.0,
        "control_time_s": 20.0,
        "terminate_on_success": false
      },
      "inverse_kinematics": {
        "urdf_path": "path/to/robot.urdf",
        "target_frame_name": "end_effector",
        "end_effector_bounds": {
          "min": [0.16, -0.08, 0.03],
          "max": [0.24, 0.2, 0.1]
        },
        "end_effector_step_sizes": {
          "x": 0.02,
          "y": 0.02,
          "z": 0.02
        }
      }
    },
    "robot": {
      "type": "so101_follower",
      "port": "/dev/ttyACM0",
      "id": "my_awesome_follower_arm"
    },
    "teleop": {
      "type": "so101_leader",
      "port": "/dev/ttyACM1",
      "id": "my_awesome_leader_arm",
      "use_degrees": true
    }
  },
  "dataset": {
    "repo_id": "seeedstudio123/hilserl_demo",
    "root": null,
    "task": "pick_and_lift",
    "num_episodes_to_record": 15,
    "replay_episode": 0,
    "push_to_hub": false
  },
  "mode": "record",
  "device": "cpu"
}
```

**录制命令**：
```bash
python -m lerobot.rl.gym_manipulator --config_path env_config.json
```

#### 阶段 3：处理数据集（确定 ROI）

使用交互式裁剪工具确定图像 ROI：

```bash
python -m lerobot.rl.crop_dataset_roi --repo-id seeedstudio123/hilserl_demo
```

**输出示例**：
```
observation.images.side: [180, 207, 180, 200]
observation.images.front: [180, 250, 120, 150]
```

更新配置文件中的 `crop_params_dict`。

#### 阶段 4：训练奖励分类器（可选）

**收集奖励分类器数据集**：
```json
{
  "env": {
    "processor": {
      "reset": {
        "terminate_on_success": false  // 重要：收集更多成功样本
      }
    }
  },
  "dataset": {
    "repo_id": "seeedstudio123/reward_classifier_data",
    "num_episodes_to_record": 20
  },
  "mode": "record"
}
```

**训练分类器**：
```json
{
  "policy": {
    "type": "reward_classifier",
    "model_name": "helper2424/resnet10",
    "model_type": "cnn",
    "num_cameras": 2,
    "num_classes": 2,
    "hidden_dim": 256,
    "dropout_rate": 0.1,
    "learning_rate": 1e-4,
    "device": "cuda",
    "input_features": {
      "observation.images.front": {
        "type": "VISUAL",
        "shape": [3, 128, 128]
      },
      "observation.images.side": {
        "type": "VISUAL",
        "shape": [3, 128, 128]
      }
    }
  }
}
```

```bash
lerobot-train --config_path reward_classifier_config.json
```

#### 阶段 5：Actor-Learner 训练

**启动 Learner**（终端 1）：
```bash
python -m lerobot.rl.learner --config_path train_config.json
```

**启动 Actor**（终端 2）：
```bash
python -m lerobot.rl.actor --config_path train_config.json
```

**训练配置示例** (`train_config.json`)：
```json
{
  "policy": {
    "type": "sac",
    "device": "cuda",
    "storage_device": "cuda",
    "vision_encoder_name": "helper2424/resnet10",
    "freeze_vision_encoder": true,
    "online_steps": 100000,
    "online_buffer_capacity": 100000,
    "offline_buffer_capacity": 100000,
    "temperature_init": 0.01,
    "actor_learner_config": {
      "policy_parameters_push_frequency": 2
    },
    "input_features": {
      "observation.images.front": {
        "type": "VISUAL",
        "shape": [3, 128, 128]
      },
      "observation.images.side": {
        "type": "VISUAL",
        "shape": [3, 128, 128]
      },
      "observation.state": {
        "type": "STATE",
        "shape": [6]
      }
    },
    "output_features": {
      "action": {
        "type": "ACTION",
        "shape": [7]
      }
    }
  },
  "env": {
    "type": "gym_manipulator",
    "processor": {
      "image_preprocessing": {
        "crop_params_dict": {
          "observation.images.side": [180, 207, 180, 200],
          "observation.images.front": [180, 250, 120, 150]
        },
        "resize_size": [128, 128]
      },
      "reward_classifier": {
        "pretrained_path": "path/to/reward_classifier",
        "success_threshold": 0.7,
        "success_reward": 1.0
      }
    },
    "robot": {
      "type": "so101_follower",
      "port": "/dev/ttyACM0",
      "id": "my_awesome_follower_arm"
    },
    "teleop": {
      "type": "so101_leader",
      "port": "/dev/ttyACM1",
      "id": "my_awesome_leader_arm"
    }
  },
  "dataset": {
    "repo_id": "seeedstudio123/hilserl_demo",
    "task": "pick_and_lift"
  }
}
```

### 3.3 人类干预策略

**关键提示**：
- ✅ 训练开始时允许策略探索几个回合
- ✅ 避免长时间干预，只在机器人偏离轨道时快速纠正
- ✅ 理想情况下，干预率应随训练逐渐下降
- ✅ 使用游戏手柄右上角扳机键（或键盘 `Space`）进行干预

**干预率监控**：
- 通过 WandB 仪表板监控干预率
- 成功的实验：开始时需要频繁干预，随后干预率逐渐降低

---

## 四、关键配置参数

### 4.1 环境配置 (HILSerlRobotEnvConfig)

```python
class HILSerlRobotEnvConfig:
    robot: RobotConfig                    # 主机器人（Follower）
    teleop: TeleoperatorConfig            # 遥操作设备（Leader 或游戏手柄）
    processor: HILSerlProcessorConfig    # 处理器配置
    name: str = "real_robot"
    task: str | None = None
    fps: int = 10                        # 控制频率
```

### 4.2 处理器配置 (HILSerlProcessorConfig)

```python
class HILSerlProcessorConfig:
    control_mode: str = "leader"         # "gamepad" 或 "leader"
    observation: ObservationConfig
    image_preprocessing: ImagePreprocessingConfig
    gripper: GripperConfig
    reset: ResetConfig
    inverse_kinematics: InverseKinematicsConfig
    reward_classifier: RewardClassifierConfig
    max_gripper_pos: float = 100.0
```

### 4.3 SAC 配置关键参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `temperature_init` | 1e-2 | 初始熵温度，控制探索程度 |
| `policy_parameters_push_frequency` | 4s | Learner 向 Actor 推送权重的频率 |
| `storage_device` | "cpu" | 策略参数存储设备（建议 "cuda"） |
| `vision_encoder_name` | None | 视觉编码器（HIL-SERL 用 "helper2424/resnet10"） |
| `freeze_vision_encoder` | True | 是否冻结视觉编码器 |
| `online_steps` | 1000000 | 在线训练步数 |
| `online_buffer_capacity` | 100000 | 在线回放缓冲区容量 |

### 4.4 图像预处理推荐

- **分辨率**：128×128（默认）或 64×64（节省 GPU 内存）
- **裁剪**：必须裁剪到相关工作空间区域，排除背景干扰
- **格式**：RGB，归一化到 [0, 1]

---

## 五、与当前项目的对接

### 5.1 当前项目状态

✅ **已完成**：
- SO101 机器人配置（Follower + Leader）
- 三个摄像头配置（front, side, top）
- ACT 模型训练流程
- 数据采集系统（支持多轮采集）

✅ **可用资源**：
- 8 轮数据集（162 个回合，55,235 帧）
- 训练好的 ACT 模型（loss 0.478）
- 完整的数据采集脚本

### 5.2 对接 HIL-SERL 的准备工作

#### 需要添加的组件

1. **安装 HIL-SERL 扩展**：
```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
pip install -e ".[hilserl]"
```

2. **创建 URDF 文件**：
   - SO101 机器人的 URDF 文件（用于逆运动学）
   - 检查 `lerobot/model/kinematics.py` 是否支持 SO101

3. **配置工作空间边界**：
   - 使用 `lerobot-find-joint-limits` 确定末端执行器边界
   - 根据任务调整边界范围

4. **准备奖励分类器数据集**：
   - 收集带成功/失败标签的数据
   - 训练奖励分类器（可选，但推荐）

### 5.3 配置文件适配

基于当前项目的配置，需要创建以下配置文件：

1. **`env_config_so101.json`** - 环境配置
2. **`train_config_hilserl_so101.json`** - 训练配置
3. **`reward_classifier_config.json`** - 奖励分类器配置（可选）

### 5.4 摄像头配置适配

当前项目使用三个摄像头：
- `front`: `/dev/video0` (640×480)
- `side`: `/dev/video2` (640×480, MJPG)
- `top`: `/dev/video8` (640×400)

HIL-SERL 配置需要：
- 裁剪参数（ROI）
- 调整到 128×128 或 64×64
- 确保特征名称一致

---

## 六、实施建议

### 6.1 分阶段实施计划

#### 阶段 1：环境准备（1-2 天）
- [ ] 安装 HIL-SERL 扩展
- [ ] 获取/创建 SO101 URDF 文件
- [ ] 确定工作空间边界
- [ ] 测试遥操作和摄像头

#### 阶段 2：演示数据收集（2-3 天）
- [ ] 收集 15-20 个演示回合
- [ ] 确定图像 ROI 裁剪参数
- [ ] 处理数据集（裁剪和调整大小）

#### 阶段 3：奖励分类器（可选，2-3 天）
- [ ] 收集带标签的数据集
- [ ] 训练奖励分类器
- [ ] 验证分类器性能

#### 阶段 4：Actor-Learner 训练（持续）
- [ ] 配置训练参数
- [ ] 启动 Learner 和 Actor
- [ ] 监控训练进度（WandB）
- [ ] 进行人类干预
- [ ] 调整超参数

### 6.2 关键注意事项

1. **任务选择**：
   - 从简单任务开始（推方块、抓取方块）
   - 避免超长时域任务（5-10 秒完成）
   - 确保任务在摄像头视野内

2. **人类干预策略**：
   - 开始时允许探索
   - 只在必要时快速干预
   - 监控干预率下降趋势

3. **超参数调优**：
   - `temperature_init`: 从 1e-2 开始
   - `policy_parameters_push_frequency`: 1-2 秒（更快更新）
   - `storage_device`: 使用 "cuda"（如果 GPU 内存充足）

4. **安全措施**：
   - 设置末端执行器边界
   - 监控关节限制
   - 准备紧急停止机制

### 6.3 预期结果

- **训练时间**：1-2.5 小时达到高成功率
- **成功率**：相比模仿学习提升 2 倍
- **执行速度**：提升 1.8 倍
- **干预率**：从高到低逐渐下降

---

## 七、参考资料

### 7.1 官方文档
- [HIL-SERL 教程](https://huggingface.co/docs/lerobot/en/hilserl)
- [SO101 配置指南](https://huggingface.co/docs/lerobot/en/so101)
- [LeRobot 配置示例](https://huggingface.co/datasets/lerobot/config_examples)

### 7.2 论文与代码
- **论文**：Luo et al., 2024. "Precise and Dexterous Robotic Manipulation via Human-in-the-Loop Reinforcement Learning"
- **GitHub**：https://github.com/rail-berkeley/hil-serl
- **项目主页**：https://hil-serl.github.io/

### 7.3 社区支持
- [LeRobot Discord](https://discord.com/invite/s3KuuzsPFb)
- [GitHub Issues](https://github.com/huggingface/lerobot/issues)

---

## 八、总结

HIL-SERL 是一个强大的框架，能够在真实机器人上实现高效的强化学习训练。通过结合人类演示、在线学习和人类干预，可以在 1-2.5 小时内达到接近完美的任务成功率。

**关键优势**：
- ✅ 样本效率高
- ✅ 训练时间短
- ✅ 支持复杂灵巧操作任务
- ✅ 人类干预提供安全保障

**实施挑战**：
- ⚠️ 需要 URDF 文件（逆运动学）
- ⚠️ 需要仔细配置工作空间边界
- ⚠️ 人类干预策略需要经验
- ⚠️ 超参数调优需要实验

**建议**：
从简单任务开始，逐步积累经验，然后扩展到更复杂的任务。利用当前项目已有的数据采集和训练基础设施，可以快速开始 HIL-SERL 实验。

---

**报告生成时间**：2026-01-23  
**项目路径**：`/home/leaprobotics002/project/lerobot_upstream_ws`  
**当前状态**：ACT 模型训练完成，准备开始 HIL-SERL 实验
