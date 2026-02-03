# HIL-SERL 快速开始指南

## 前置检查清单

### ✅ 硬件准备
- [ ] SO101 Follower 臂已连接（`/dev/ttyACM0`）
- [ ] SO101 Leader 臂已连接（`/dev/ttyACM1`）
- [ ] 三个摄像头已连接（video0, video2, video8）
- [ ] Nvidia GPU 可用
- [ ] 游戏手柄（可选，推荐）

### ✅ 软件准备
- [ ] LeRobot 环境已激活
- [ ] HIL-SERL 扩展已安装
- [ ] 机器人已校准

---

## 第一步：安装 HIL-SERL 扩展

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
pip install -e ".[hilserl]"
```

验证安装：
```bash
python -c "from lerobot.rl import gym_manipulator; print('✓ HIL-SERL 已安装')"
```

---

## 第二步：确定工作空间边界

```bash
lerobot-find-joint-limits \
  --robot.type=so101_follower \
  --robot.port=/dev/ttyACM0 \
  --robot.id=my_awesome_follower_arm \
  --teleop.type=so101_leader \
  --teleop.port=/dev/ttyACM1 \
  --teleop.id=my_awesome_leader_arm
```

**操作**：
1. 移动 Leader 臂，让 Follower 臂在任务工作空间内移动
2. 记录输出的最大/最小末端执行器位置
3. 将这些值用于后续配置

---

## 第三步：收集演示数据

创建 `env_config_record.json`：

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
        "urdf_path": null,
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
      "id": "my_awesome_follower_arm",
      "cameras": {
        "front": {
          "type": "opencv",
          "index_or_path": "/dev/video0",
          "width": 640,
          "height": 480,
          "fps": 30,
          "warmup_s": 3
        },
        "side": {
          "type": "opencv",
          "index_or_path": "/dev/video2",
          "width": 640,
          "height": 480,
          "fps": 30,
          "fourcc": "MJPG",
          "warmup_s": 2
        }
      }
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
python -m lerobot.rl.gym_manipulator --config_path env_config_record.json
```

**操作提示**：
- 使用 Leader 臂控制 Follower 臂完成任务
- 按 `s` 标记成功，`ESC` 标记失败
- 完成 15 个成功回合

---

## 第四步：确定图像 ROI

```bash
python -m lerobot.rl.crop_dataset_roi --repo-id seeedstudio123/hilserl_demo
```

**操作**：
1. 对每个摄像头视图，在图像上绘制矩形选择 ROI
2. 按 `c` 确认选择
3. 记录输出的裁剪参数

更新配置文件中的 `crop_params_dict`。

---

## 第五步：训练奖励分类器（可选但推荐）

### 5.1 收集分类器数据

使用相同的 `env_config_record.json`，但设置：
```json
{
  "dataset": {
    "repo_id": "seeedstudio123/reward_classifier_data",
    "num_episodes_to_record": 20
  },
  "env": {
    "processor": {
      "reset": {
        "terminate_on_success": false
      }
    }
  }
}
```

### 5.2 训练分类器

创建 `reward_classifier_config.json`：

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
    "use_amp": true,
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
  },
  "dataset": {
    "repo_id": "seeedstudio123/reward_classifier_data",
    "task": "pick_and_lift"
  },
  "training": {
    "output_dir": "outputs/train/reward_classifier",
    "batch_size": 32,
    "num_epochs": 50
  }
}
```

```bash
lerobot-train --config_path reward_classifier_config.json
```

---

## 第六步：Actor-Learner 训练

### 6.1 创建训练配置

创建 `train_config_hilserl.json`：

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
      "learner_host": "127.0.0.1",
      "learner_port": 50051,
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
    "name": "real_robot",
    "fps": 10,
    "processor": {
      "control_mode": "leader",
      "observation": {
        "display_cameras": false
      },
      "image_preprocessing": {
        "crop_params_dict": {
          "observation.images.front": [180, 250, 120, 150],
          "observation.images.side": [180, 207, 180, 200]
        },
        "resize_size": [128, 128]
      },
      "gripper": {
        "use_gripper": true,
        "gripper_penalty": 0.0
      },
      "reset": {
        "reset_time_s": 5.0,
        "control_time_s": 20.0,
        "terminate_on_success": true
      },
      "inverse_kinematics": {
        "end_effector_bounds": {
          "min": [0.16, -0.08, 0.03],
          "max": [0.24, 0.2, 0.1]
        },
        "end_effector_step_sizes": {
          "x": 0.02,
          "y": 0.02,
          "z": 0.02
        }
      },
      "reward_classifier": {
        "pretrained_path": "outputs/train/reward_classifier/checkpoints/best",
        "success_threshold": 0.7,
        "success_reward": 1.0
      }
    },
    "robot": {
      "type": "so101_follower",
      "port": "/dev/ttyACM0",
      "id": "my_awesome_follower_arm",
      "cameras": {
        "front": {
          "type": "opencv",
          "index_or_path": "/dev/video0",
          "width": 640,
          "height": 480,
          "fps": 30,
          "warmup_s": 3
        },
        "side": {
          "type": "opencv",
          "index_or_path": "/dev/video2",
          "width": 640,
          "height": 480,
          "fps": 30,
          "fourcc": "MJPG",
          "warmup_s": 2
        }
      }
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
    "task": "pick_and_lift",
    "root": null
  },
  "wandb": {
    "enable": true,
    "project": "hilserl_so101"
  }
}
```

### 6.2 启动训练

**终端 1 - Learner**：
```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
python -m lerobot.rl.learner --config_path train_config_hilserl.json
```

**终端 2 - Actor**：
```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
python -m lerobot.rl.actor --config_path train_config_hilserl.json
```

### 6.3 人类干预

**使用 Leader 臂干预**：
- 按 `Space` 键接管控制
- 再次按 `Space` 交还控制权
- 按 `s` 标记成功，`ESC` 标记失败

**监控训练**：
- 打开 WandB 仪表板查看训练进度
- 监控干预率（应逐渐下降）
- 监控成功率（应逐渐上升）

---

## 常见问题

### Q1: 找不到 URDF 文件
**A**: 对于 SO101，可以暂时不使用逆运动学，直接在关节空间训练。设置 `inverse_kinematics.urdf_path: null`。

### Q2: 摄像头连接失败
**A**: 检查摄像头设备路径，增加 `warmup_s` 参数，确保摄像头权限正确。

### Q3: 训练不稳定
**A**: 
- 降低 `temperature_init`（如 1e-3）
- 增加 `policy_parameters_push_frequency`（更频繁更新）
- 检查工作空间边界是否合理

### Q4: 干预率不下降
**A**: 
- 检查演示数据质量
- 调整超参数（学习率、温度等）
- 确保任务难度适中

---

## 下一步

1. 完成简单任务后，尝试更复杂的任务
2. 调整超参数优化性能
3. 收集更多演示数据提升效果
4. 尝试不同的奖励分类器架构

---

**参考文档**：
- 完整调研报告：`HIL-SERL_复现调研报告.md`
- 官方教程：https://huggingface.co/docs/lerobot/en/hilserl
