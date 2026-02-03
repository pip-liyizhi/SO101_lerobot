# SO101 遥操作代码解析

## 📋 代码结构

LeRobot 的遥操作系统由以下几个核心组件组成：

### 1. 遥操作主循环 (`lerobot_teleoperate.py`)

**位置**: `my_scripts/lerobot_teleoperate.py`

**核心函数**: `teleop_loop()`

```python
def teleop_loop(
    teleop: Teleoperator,      # Leader arm (遥操作设备)
    robot: Robot,               # Follower arm (执行机器人)
    fps: int,                   # 控制频率 (默认 60 Hz)
    ...
):
    while True:
        # 1. 获取机器人观察（可选，主要用于可视化）
        obs = robot.get_observation()
        
        # 2. 从 Leader 读取动作
        raw_action = teleop.get_action()
        
        # 3. 处理动作（通过处理器管道）
        teleop_action = teleop_action_processor((raw_action, obs))
        robot_action_to_send = robot_action_processor((teleop_action, obs))
        
        # 4. 发送动作到 Follower
        robot.send_action(robot_action_to_send)
        
        # 5. 显示数据（可选）
        if display_data:
            log_rerun_data(observation=obs_transition, action=teleop_action)
```

**工作流程**:
1. **读取 Leader 位置**: `teleop.get_action()` 读取 Leader arm 的当前关节位置
2. **处理动作**: 通过处理器管道处理动作（归一化、缩放等）
3. **发送到 Follower**: `robot.send_action()` 将处理后的动作发送到 Follower arm
4. **循环**: 以 60 Hz 的频率重复上述过程

### 2. SO101 Leader 实现 (`so101_leader.py`)

**位置**: `lerobot/teleoperators/so101_leader/so101_leader.py`

**关键方法**:

```python
class SO101Leader(Teleoperator):
    def get_action(self) -> dict[str, float]:
        """读取 Leader arm 的当前关节位置"""
        start = time.perf_counter()
        # 同步读取所有关节的当前位置
        action = self.bus.sync_read("Present_Position")
        # 转换为标准格式: {"shoulder_pan.pos": value, ...}
        action = {f"{motor}.pos": val for motor, val in action.items()}
        dt_ms = (time.perf_counter() - start) * 1e3
        logger.debug(f"{self} read action: {dt_ms:.1f}ms")
        return action
```

**关节映射**:
- `shoulder_pan` (ID: 1) - 肩部旋转
- `shoulder_lift` (ID: 2) - 肩部抬升
- `elbow_flex` (ID: 3) - 肘部弯曲
- `wrist_flex` (ID: 4) - 腕部弯曲
- `wrist_roll` (ID: 5) - 腕部旋转
- `gripper` (ID: 6) - 夹爪

### 3. SO101 Follower 实现 (`so101_follower.py`)

**位置**: `lerobot/robots/so101_follower/so101_follower.py`

**关键方法**:

```python
class SO101Follower(Robot):
    def send_action(self, action: dict[str, float]) -> None:
        """将动作发送到 Follower arm"""
        # 1. 提取关节位置值
        positions = {}
        for motor in self.bus.motors:
            key = f"{motor}.pos"
            if key in action:
                positions[motor] = action[key]
        
        # 2. 同步写入所有关节的目标位置
        self.bus.sync_write("Goal_Position", positions)
```

**工作流程**:
1. 接收标准格式的动作: `{"shoulder_pan.pos": value, ...}`
2. 提取每个关节的位置值
3. 通过 `sync_write` 同步写入所有关节的目标位置
4. 电机自动移动到目标位置

## 🔄 完整数据流

```
Leader Arm (物理设备)
    ↓
SO101Leader.get_action()
    ↓ 读取关节位置 (60 Hz)
    ↓
teleop_loop() 处理动作
    ↓
SO101Follower.send_action()
    ↓ 写入目标位置
    ↓
Follower Arm (物理设备)
    ↓ 跟随 Leader 运动
```

## 🚀 启动遥操作

### 命令格式

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader \
    --display_data=true  # 可选：显示实时数据
```

### 参数说明

- `--robot.type`: Follower 机器人类型
- `--robot.port`: Follower 串口路径
- `--robot.id`: Follower 校准 ID（必须与校准时的 ID 一致）
- `--teleop.type`: Leader 遥操作设备类型
- `--teleop.port`: Leader 串口路径
- `--teleop.id`: Leader 校准 ID（必须与校准时的 ID 一致）
- `--display_data`: 是否显示实时数据（使用 Rerun 可视化）
- `--fps`: 控制频率（默认 60 Hz）

## 📊 代码执行流程

### 初始化阶段

1. **创建配置对象**:
   ```python
   teleop_config = SO101LeaderConfig(port="/dev/ttyACM1", id="my_so101_leader")
   robot_config = SO101FollowerConfig(port="/dev/ttyACM0", id="my_so101_follower")
   ```

2. **创建设备实例**:
   ```python
   teleop = SO101Leader(teleop_config)
   robot = SO101Follower(robot_config)
   ```

3. **连接设备**:
   ```python
   teleop.connect()  # 连接 Leader，加载校准
   robot.connect()    # 连接 Follower，加载校准
   ```

### 运行阶段

1. **主循环启动** (`teleop_loop`):
   - 以 60 Hz 频率运行
   - 每次循环约 16.67 ms

2. **读取 Leader 位置**:
   ```python
   raw_action = teleop.get_action()
   # 返回: {"shoulder_pan.pos": 0.5, "shoulder_lift.pos": -0.3, ...}
   ```

3. **处理动作**:
   - 通过 `teleop_action_processor` 处理原始动作
   - 通过 `robot_action_processor` 处理机器人动作
   - 可能包括归一化、缩放、限幅等

4. **发送到 Follower**:
   ```python
   robot.send_action(robot_action_to_send)
   # 内部调用: bus.sync_write("Goal_Position", positions)
   ```

5. **显示数据**（如果启用）:
   - 在控制台显示关节位置
   - 在 Rerun 中可视化

## 🔍 关键代码位置

### 1. 遥操作主脚本
- **文件**: `my_scripts/lerobot_teleoperate.py`
- **函数**: `teleop_loop()` (第 109-182 行)
- **入口**: `main()` (第 219-221 行)

### 2. Leader 实现
- **文件**: `lerobot/teleoperators/so101_leader/so101_leader.py`
- **类**: `SO101Leader`
- **关键方法**: `get_action()` (第 139-145 行)

### 3. Follower 实现
- **文件**: `lerobot/robots/so101_follower/so101_follower.py`
- **类**: `SO101Follower`
- **关键方法**: `send_action()` (需要查看具体实现)

### 4. 电机总线
- **文件**: `lerobot/motors/motors_bus.py`
- **类**: `MotorsBus`
- **关键方法**: 
  - `sync_read()` - 同步读取多个电机位置
  - `sync_write()` - 同步写入多个电机目标位置

## ⚙️ 配置和校准

### 校准文件位置

```
~/.lerobot/calibrations/
├── my_so101_follower.json  # Follower 校准
└── my_so101_leader.json    # Leader 校准
```

### 校准内容

每个校准文件包含：
- `homing_offset`: 零点偏移
- `range_min`: 最小位置
- `range_max`: 最大位置
- `drive_mode`: 驱动模式

## 🎯 使用示例

### 基本遥操作

```bash
cd lerobot
source venv/bin/activate

lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

### 带可视化的遥操作

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader \
    --display_data=true
```

### 退出

- 按 `Ctrl+C` 退出遥操作
- 系统会自动断开连接并清理资源

## 📝 注意事项

1. **校准 ID 必须一致**: 所有命令必须使用相同的 `--robot.id` 和 `--teleop.id`
2. **端口必须正确**: 使用实际检测到的端口（如 `/dev/ttyACM0`）
3. **频率控制**: 默认 60 Hz，可以通过 `--fps` 调整
4. **动作处理**: 动作会经过处理器管道，可能包括归一化和限幅
5. **同步写入**: 使用 `sync_write` 确保所有关节同时移动
