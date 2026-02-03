# SO101 平台设置和纠正指南

基于 LeRobot 官方文档的 SO101 arm 平台完整配置指南。

## 📋 目录

1. [硬件要求](#硬件要求)
2. [初始配置](#初始配置)
3. [校准步骤](#校准步骤)
4. [常见问题纠正](#常见问题纠正)
5. [部署模型](#部署模型)

## 🔧 硬件要求

### SO101 规格

- **关节数量**: 6 个（Leader 和 Follower 各 6 个）
- **电机型号**: STS3215 舵机
- **通信方式**: UART 总线（MotorBus）
- **电源要求**:
  - Leader: 5V 或 7.4V
  - Follower (标准): 5V
  - Follower (Pro): 12V

### 必需组件

- Leader arm（遥操作设备）
- Follower arm（执行机器人）
- USB 转串口适配器（每个 arm 一个）
- 摄像头（可选，用于视觉输入）

## 🚀 初始配置

### 步骤 1: 检查串口设备

```bash
# 查看可用串口
ls -l /dev/ttyUSB* /dev/ttyACM*

# 查找电机总线端口
lerobot-find-motors-bus-port
```

### 步骤 2: 检查 SO101 模块

```bash
cd lerobot
source venv/bin/activate
python my_scripts/check_so101_platform.py
```

### 步骤 3: 配置端口

根据检测结果，记录：
- Follower port: `/dev/ttyUSB0` (示例)
- Leader port: `/dev/ttyUSB1` (示例)

## 📐 校准步骤

### 校准 Follower

```bash
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_so101_follower
```

**重要**: 
- 确保机器人处于零位姿态
- 校准过程中不要移动机器人
- 保存校准 ID，后续操作需要使用相同的 ID

### 校准 Leader

```bash
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyUSB1 \
    --teleop.id=my_so101_leader
```

## ✅ 测试遥操作

校准完成后，测试遥操作：

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyUSB1 \
    --teleop.id=my_so101_leader
```

如果 Leader 移动时 Follower 能正确跟随，说明配置正确。

## 🔍 常见问题纠正

### 问题 1: 串口权限错误

**错误**: `Permission denied: /dev/ttyUSB0`

**解决**:
```bash
# 添加用户到 dialout 组
sudo usermod -a -G dialout $USER

# 重新登录或运行
newgrp dialout

# 或临时设置权限
sudo chmod 666 /dev/ttyUSB0
```

### 问题 2: 电机无响应

**可能原因**:
1. 端口号错误
2. 波特率不匹配
3. 电机 ID 配置错误
4. 电源未连接

**解决**:
```bash
# 1. 重新查找端口
lerobot-find-motors-bus-port

# 2. 检查电机 ID（应该是 1-6）
# 3. 确认电源连接
# 4. 检查波特率（默认 1000000）
```

### 问题 3: 校准失败

**可能原因**:
1. 机器人未在零位
2. 电机连接不稳定
3. 校准 ID 冲突

**解决**:
```bash
# 1. 确保机器人处于零位姿态
# 2. 检查所有电机连接
# 3. 使用不同的 ID 重新校准
lerobot-calibrate --robot.id=my_so101_follower_v2
```

### 问题 4: 动作不匹配

**可能原因**:
1. Leader 和 Follower 校准不一致
2. 关节顺序错误
3. 电机 ID 映射错误

**解决**:
- 重新校准 Leader 和 Follower，确保在相同姿态下校准
- 检查配置文件中的关节顺序

### 问题 5: 摄像头问题

**错误**: 模型推理时摄像头输入异常

**解决**:
```bash
# 检查摄像头
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera OK' if cap.isOpened() else 'Camera Failed')"

# 在配置中确保摄像头名称匹配训练时的名称
# 例如: "front", "camera_0" 等
```

## 🎯 部署模型

### 使用 ACT 模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --control.policy.path=YOUR_ACT_MODEL \
    --dataset.repo_id=YOUR_USERNAME/eval_so101 \
    --dataset.num_episodes=10 \
    --dataset.single_task="Pick up the block"
```

### 使用 Pi 0.5 模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyUSB0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --control.policy.path=lerobot/pi05_base \
    --dataset.repo_id=YOUR_USERNAME/eval_so101_pi05 \
    --dataset.num_episodes=10 \
    --dataset.single_task="Pick up the block"
```

## 📝 配置检查清单

- [ ] 串口设备已识别
- [ ] 电机总线端口已找到
- [ ] Follower 已校准
- [ ] Leader 已校准
- [ ] 遥操作测试通过
- [ ] 摄像头已配置（如需要）
- [ ] 校准 ID 已记录并在所有命令中使用

## 🔗 参考资源

- [SO101 官方文档](https://huggingface.co/docs/lerobot/so101)
- [SO101 组装指南](https://huggingface.co/docs/lerobot/assemble_so101)
- [LeRobot 硬件集成](https://huggingface.co/docs/lerobot/en/integrate_hardware)

## 🛠️ 诊断工具

运行诊断脚本检查平台状态：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/check_so101_platform.py
```

这个脚本会检查：
- ✓ SO101 模块可用性
- ✓ 串口设备
- ✓ 电机总线
- ✓ 校准状态
- ✓ 摄像头
- ✓ 生成配置模板
