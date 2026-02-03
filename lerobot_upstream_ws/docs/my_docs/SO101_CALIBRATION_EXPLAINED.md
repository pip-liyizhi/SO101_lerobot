# SO101 校准流程解释

## 📋 你看到的输出（不是错误）

```
INFO: my_so101_follower SO101Follower connected.
Press ENTER to use provided calibration file associated with the id my_so101_follower, 
or type 'c' and press ENTER to run calibration:
```

这是**正常的校准提示**，不是错误！

## 🔍 流程说明

### 情况 1: 已有校准文件

如果之前已经校准过（使用相同的 `--robot.id=my_so101_follower`），系统会：

1. **检测到已有校准文件**
2. **提示你选择**:
   - 按 `ENTER`: 使用现有校准文件（写入到电机）
   - 输入 `c` + `ENTER`: 重新运行校准

3. **你按了 ENTER** → 系统使用现有校准并写入电机
4. **完成**: `Writing calibration file...` → `disconnected`

### 情况 2: 首次校准

如果是首次校准，系统会：

1. **连接机器人**
2. **提示运行校准**: 输入 `c` 然后按 `ENTER`
3. **执行校准流程**:
   - 移动到各个位置
   - 记录关节位置
   - 保存校准文件
4. **完成校准**

## ✅ 当前状态判断

根据你的输出，你按了 `ENTER`，所以：

- ✓ 使用了**已有的校准文件**
- ✓ 校准数据已**写入到电机**
- ✓ 校准完成

**这意味着**：
- 如果之前已经校准过，现在可以直接使用
- 如果想重新校准，需要输入 `c` 然后按 `ENTER`

## 🎯 下一步操作

### 选项 1: 使用现有校准（如果校准正确）

直接测试遥操作：

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

### 选项 2: 重新校准（如果需要）

```bash
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower
```

当提示出现时，**输入 `c` 然后按 `ENTER`**，而不是直接按 `ENTER`。

## 📝 校准 Leader

现在校准 Leader（使用正确的端口）：

```bash
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

**重要**: 当提示出现时：
- 如果想**重新校准**，输入 `c` 然后按 `ENTER`
- 如果想**使用现有校准**，直接按 `ENTER`

## 🔧 校准流程详解

### 完整校准步骤（输入 'c'）

1. **连接设备** ✓
2. **提示选择** → 输入 `c` + `ENTER`
3. **校准流程**:
   - 系统会指导你移动机器人到特定位置
   - 记录每个关节的位置
   - 计算校准参数
4. **保存校准文件** → `~/.lerobot/calibrations/`
5. **写入电机** → 校准数据写入到电机控制器
6. **完成** ✓

### 使用现有校准（直接按 ENTER）

1. **连接设备** ✓
2. **检测到已有校准文件**
3. **提示选择** → 直接按 `ENTER`
4. **读取校准文件**
5. **写入电机** → 将校准数据写入到电机
6. **完成** ✓

## ⚠️ 常见误解

**误解**: "Writing calibration file... disconnected" 是错误

**实际**: 这是正常流程，表示：
- 校准数据已写入电机
- 连接已正常断开
- 校准完成

## 🎮 校准后如何控制

### 1. 测试遥操作

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

### 2. 录制数据

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader \
    --dataset.repo_id=YOUR_USERNAME/so101_dataset \
    --dataset.num_episodes=50
```

### 3. 部署模型

```bash
lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --control.policy.path=YOUR_MODEL \
    --dataset.repo_id=YOUR_USERNAME/eval_so101
```

## 📋 总结

- ✓ **Follower 校准已完成**（使用了现有校准）
- ⏭️ **下一步**: 校准 Leader（使用 `/dev/ttyACM1`）
- 🎮 **然后**: 测试遥操作，开始控制机器人
