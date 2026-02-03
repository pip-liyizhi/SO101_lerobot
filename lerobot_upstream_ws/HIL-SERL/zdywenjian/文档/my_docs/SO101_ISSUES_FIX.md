# SO101 问题修复指南

## 🔍 问题总结

### 问题 1: 校准错误

**错误**: `ValueError: Magnitude 6102 exceeds 2047`

**原因**: 
- 使用了新的校准ID `my_awesome_leader_arm`
- Leader arm 没有移动到中间位置

**解决**: ✅ **使用已有的校准ID**

### 问题 2: 缺少 Gripper 电机

**错误**: `Missing motor IDs: - 6 (expected model: 777)`

**原因**: Leader arm 只有 5 个电机，缺少 ID 6（gripper）

**解决**: 检查硬件连接，或使用已有的校准ID（可能已处理过这个问题）

## ✅ 立即解决方案

### 使用已有的校准ID

你已经有校准文件：
- Leader: `my_so101_leader`
- Follower: `my_so101_follower`

**使用这些ID运行遥操作**：

```bash
cd lerobot
source venv/bin/activate

python my_scripts/teleoperate_joint2_fix.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \  # ← 使用已有的ID
    --fps 30 \
    --joint2-scale 0.5 \
    --joint2-offset 90.0 \
    --joint3-scale 0.5
```

## 🔧 关于 Gripper 问题

### 检查 Gripper 连接

如果 Leader arm 应该有 gripper，检查：

1. **物理连接**
   - Gripper 电机是否安装
   - 通信线是否连接
   - 电源是否连接

2. **电机 ID**
   - 确认 gripper 的 ID 是 6
   - 如果不是，需要重新配置

3. **如果确实没有 Gripper**

如果 Leader arm 确实只有 5 个电机（没有 gripper），这是正常的。但标准 SO101Leader 代码需要 6 个电机。

**临时解决方案**：
- 使用已有的校准ID（可能已经处理过这个问题）
- 或者连接 gripper 电机

## 📋 快速检查清单

- [ ] 使用已有的校准ID（`my_so101_leader`，不要用新的）
- [ ] 检查 Leader arm 的 gripper 连接
- [ ] 如果 gripper 确实不存在，使用已有的校准ID（可能已适配）

## 🎯 推荐操作

1. **立即使用已有的校准ID**：
   ```bash
   python my_scripts/teleoperate_joint2_fix.py \
       --follower-id my_so101_follower \
       --leader-id my_so101_leader \
       ...
   ```

2. **如果仍然报错缺少 gripper**：
   - 检查 gripper 硬件连接
   - 或者使用之前成功运行过的配置

3. **如果 gripper 确实不存在**：
   - 可以暂时不使用 gripper 控制
   - 只控制前 5 个关节
