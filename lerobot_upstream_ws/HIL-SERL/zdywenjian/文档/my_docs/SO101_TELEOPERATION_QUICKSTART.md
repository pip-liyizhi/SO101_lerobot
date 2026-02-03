# SO101 遥操作快速启动指南

## 🎯 当前状态

已检测到 2 个串口设备：
- `/dev/ttyACM0` - 建议作为 Leader
- `/dev/ttyACM1` - 建议作为 Follower

## 🚀 启动遥操作

### 方法 1: 使用快速启动脚本（推荐）

```bash
cd lerobot
source venv/bin/activate
python my_scripts/start_teleoperation.py
```

脚本会：
1. 自动检测所有可用端口
2. 让你选择 Follower 和 Leader 端口
3. 输入校准 ID
4. 自动启动遥操作

### 方法 2: 直接使用命令

```bash
cd lerobot
source venv/bin/activate

lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM1 \
    --robot.id=my_so101_follower \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM0 \
    --teleop.id=my_so101_leader \
    --display_data=true
```

**注意**: 
- 如果端口分配不同，请根据实际情况调整
- 确保使用正确的校准 ID（与校准时的 ID 一致）

## 📋 启动前检查清单

- [ ] **Leader 和 Follower 都已连接**
  ```bash
  ls -l /dev/ttyACM* /dev/ttyUSB*
  ```

- [ ] **两个设备都已校准**
  ```bash
  ls ~/.lerobot/calibrations/*so101*
  ```

- [ ] **校准 ID 正确**
  - Follower ID: `my_so101_follower`（或你使用的 ID）
  - Leader ID: `my_so101_leader`（或你使用的 ID）

- [ ] **端口权限正确**
  ```bash
  ls -l /dev/ttyACM0 /dev/ttyACM1
  # 如果权限不足，运行:
  sudo chmod 666 /dev/ttyACM0 /dev/ttyACM1
  ```

## 🎮 操作说明

### 启动后

1. **手动移动 Leader arm**
   - 缓慢移动各个关节
   - Follower arm 会同步跟随

2. **观察反馈**
   - 如果启用了 `--display_data=true`，会在控制台显示实时关节位置
   - 使用 Rerun 可视化（如果安装了）

3. **退出**
   - 按 `Ctrl+C` 退出遥操作
   - 系统会自动断开连接

### 预期行为

- ✅ Leader 移动时，Follower 应该同步跟随
- ✅ 动作应该平滑，无抖动
- ✅ 所有 6 个关节都应该响应

## 🔧 如果出现问题

### 问题 1: 端口错误

**症状**: `FileNotFoundError` 或 `Permission denied`

**解决**:
```bash
# 重新检测端口
python my_scripts/find_so101_ports.py

# 检查权限
ls -l /dev/ttyACM*
```

### 问题 2: 校准 ID 不匹配

**症状**: `Calibration file not found` 或动作异常

**解决**:
```bash
# 检查校准文件
ls ~/.lerobot/calibrations/

# 如果 ID 不同，重新校准或使用正确的 ID
```

### 问题 3: 动作不匹配

**症状**: Leader 和 Follower 动作不一致

**解决**:
1. 检查关节顺序是否正确
2. 重新校准 Leader 和 Follower
3. 确保在校准时的姿态一致

### 问题 4: 连接失败

**症状**: `DeviceNotConnectedError`

**解决**:
1. 检查硬件连接
2. 检查电源是否连接
3. 检查串口是否被其他程序占用

## 📊 代码结构

详细的代码解析请参考: `SO101_TELEOPERATION_CODE.md`

### 核心流程

```
Leader Arm (物理设备)
    ↓
SO101Leader.get_action()  # 读取关节位置 (60 Hz)
    ↓
teleop_loop() 处理动作
    ↓
SO101Follower.send_action()  # 写入目标位置
    ↓
Follower Arm (物理设备)  # 跟随 Leader 运动
```

## 🎯 下一步

遥操作成功后，你可以：

1. **录制训练数据**
   ```bash
   lerobot-record \
       --robot.type=so101_follower \
       --robot.port=/dev/ttyACM1 \
       --robot.id=my_so101_follower \
       --teleop.type=so101_leader \
       --teleop.port=/dev/ttyACM0 \
       --teleop.id=my_so101_leader \
       --dataset.repo_id=YOUR_USERNAME/so101_dataset \
       --dataset.num_episodes=50
   ```

2. **部署模型**
   ```bash
   lerobot-record \
       --robot.type=so101_follower \
       --robot.port=/dev/ttyACM1 \
       --robot.id=my_so101_follower \
       --control.policy.path=YOUR_MODEL \
       --dataset.repo_id=YOUR_USERNAME/eval_so101
   ```

## 📝 相关文档

- `SO101_TELEOPERATION_CODE.md` - 详细代码解析
- `SO101_CONTROL_GUIDE.md` - 控制指南
- `SO101_SETUP_GUIDE.md` - 设置指南
