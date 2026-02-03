# SO101 机器人控制指南

校准完成后如何控制机器人的完整指南。

## 🔍 第一步：确认端口

运行端口查找脚本：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/find_so101_ports.py
```

或手动检查：

```bash
ls -l /dev/ttyUSB* /dev/ttyACM* /dev/tty.usbmodem* 2>/dev/null
```

## 🎮 控制方式

### 方式 1: 遥操作（Leader-Follower）

如果同时连接了 Leader 和 Follower：

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

**操作**:
- 手动移动 Leader arm
- Follower arm 会同步跟随
- 按 `q` 退出

### 方式 2: 使用训练好的模型

部署 ACT 或 Pi 0.5 模型：

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --control.policy.path=YOUR_MODEL_PATH \
    --dataset.repo_id=YOUR_USERNAME/eval_so101 \
    --dataset.num_episodes=10 \
    --dataset.single_task="Pick up the block"
```

### 方式 3: 回放录制的动作

```bash
lerobot-replay \
    --dataset.repo_id=YOUR_USERNAME/your_dataset \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --episode_idx=0
```

## 📝 重要提示

### 1. 端口必须正确

- 使用实际检测到的端口（如 `/dev/ttyACM0`）
- 不要使用示例端口（如 `/dev/tty.usbmodem*`）
- 每次连接后端口可能变化

### 2. ID 必须一致

- 所有命令必须使用相同的 `--robot.id` 和 `--teleop.id`
- 这些 ID 对应校准文件
- 如果 ID 不同，需要重新校准

### 3. 校准状态

确保已校准：
```bash
ls ~/.lerobot/calibrations/*so101*
```

应该看到校准文件。

## 🔧 常见问题

### 问题 1: 端口不存在

**错误**: `FileNotFoundError: /dev/tty.usbmodem58760431551`

**解决**:
1. 运行 `python my_scripts/find_so101_ports.py` 找到实际端口
2. 使用检测到的端口（如 `/dev/ttyACM0`）
3. 不要使用示例中的端口名

### 问题 2: 只有一个设备

如果只检测到一个端口：

**选项 A**: 只有 Follower
- 可以录制数据（使用键盘控制或其他方式）
- 可以部署模型进行推理
- 无法使用 Leader-Follower 遥操作

**选项 B**: Leader 未连接
- 连接 Leader arm
- 重新运行端口检测

### 问题 3: 动作不匹配

如果 Leader 和 Follower 动作不一致：

1. 重新校准，确保在相同姿态下校准
2. 检查关节顺序
3. 验证电机 ID 映射

## 🎯 完整工作流程

### 1. 校准（已完成）

```bash
# Follower
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower

# Leader（如果连接了）
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

### 2. 测试遥操作

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

### 3. 录制训练数据

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader \
    --dataset.repo_id=YOUR_USERNAME/so101_dataset \
    --dataset.num_episodes=50 \
    --dataset.single_task="Pick up the block"
```

### 4. 部署模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --control.policy.path=YOUR_MODEL \
    --dataset.repo_id=YOUR_USERNAME/eval_so101 \
    --dataset.num_episodes=10
```

## 📋 快速参考

### 查找端口
```bash
python my_scripts/find_so101_ports.py
```

### 遥操作
```bash
lerobot-teleoperate --robot.type=so101_follower --robot.port=PORT --robot.id=ID --teleop.type=so101_leader --teleop.port=PORT --teleop.id=ID
```

### 录制数据
```bash
lerobot-record --robot.type=so101_follower --robot.port=PORT --robot.id=ID --teleop.type=so101_leader --teleop.port=PORT --teleop.id=ID --dataset.repo_id=YOUR_DATASET
```

### 部署模型
```bash
lerobot-record --robot.type=so101_follower --robot.port=PORT --robot.id=ID --control.policy.path=MODEL_PATH
```
