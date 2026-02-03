# SO101 当前状态和纠正方案

## 🔍 当前检测结果

- **检测到的端口**: `/dev/ttyACM0` (CH340/CH341 USB 转串口)
- **问题**: 只找到 1 个端口，可能只有 Follower 连接
- **错误端口**: `/dev/tty.usbmodem58760431551` 不存在（这是 macOS 示例端口）

## ✅ 已完成的步骤

1. ✓ 依赖已安装（`scservo_sdk`）
2. ✓ SO101 模块可用
3. ✓ 端口已识别：`/dev/ttyACM0`

## 🎯 纠正方案

### 方案 1: 只有 Follower（当前情况）

如果只有 Follower arm 连接，可以：

#### A. 测试连接

```bash
cd lerobot
source venv/bin/activate

python my_scripts/control_so101_follower_only.py --test-connection \
    --port=/dev/ttyACM0 \
    --robot-id=my_so101_follower
```

#### B. 部署模型进行自动控制

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --control.policy.path=lerobot/pi05_base \
    --dataset.repo_id=YOUR_USERNAME/eval_so101 \
    --dataset.num_episodes=10 \
    --dataset.single_task="Pick up the block"
```

#### C. 回放录制的动作

```bash
lerobot-replay \
    --dataset.repo_id=YOUR_USERNAME/your_dataset \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --episode_idx=0
```

### 方案 2: Leader 也连接了（但端口不同）

如果 Leader 也连接了，但端口名不同：

#### 查找 Leader 端口

```bash
# 方法1: 查看所有 USB 设备
lsusb

# 方法2: 拔插 Leader，观察端口变化
# 拔掉 Leader，运行:
ls -l /dev/ttyACM* /dev/ttyUSB*

# 插上 Leader，再运行:
ls -l /dev/ttyACM* /dev/ttyUSB*

# 新出现的端口就是 Leader
```

#### 如果找到 Leader 端口（例如 `/dev/ttyACM1`）

```bash
# 1. 校准 Leader
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader

# 2. 遥操作
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

## 📋 正确的命令（使用实际端口）

### 校准 Follower（使用正确端口）

```bash
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower
```

### 测试连接

```bash
python my_scripts/control_so101_follower_only.py --test-connection \
    --port=/dev/ttyACM0 \
    --robot-id=my_so101_follower
```

### 部署模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --control.policy.path=YOUR_MODEL \
    --dataset.repo_id=YOUR_USERNAME/eval_so101 \
    --dataset.num_episodes=10
```

## ⚠️ 重要提示

1. **端口必须正确**: 使用 `/dev/ttyACM0`（实际检测到的），不要使用示例端口
2. **ID 必须一致**: 所有命令使用相同的 `--robot.id`
3. **如果 Leader 未连接**: 无法使用 Leader-Follower 遥操作，但可以：
   - 部署模型进行自动控制
   - 回放录制的动作
   - 使用其他控制方式（如果支持）

## 🔧 如果 Leader 也连接了

运行以下命令查找 Leader 端口：

```bash
# 查看所有 USB 设备
lsusb | grep -i "serial\|ch340\|ch341"

# 或拔插测试
# 1. 记录当前端口
ls -l /dev/ttyACM* > /tmp/ports_before.txt

# 2. 拔掉 Leader，记录
ls -l /dev/ttyACM* > /tmp/ports_after.txt

# 3. 对比找出 Leader 端口
diff /tmp/ports_before.txt /tmp/ports_after.txt
```

## 📝 下一步

1. **确认硬件连接**: Leader 是否也连接了？
2. **如果只有 Follower**: 使用模型部署或回放功能
3. **如果 Leader 也连接了**: 找到 Leader 端口，然后进行遥操作
