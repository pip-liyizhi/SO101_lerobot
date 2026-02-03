# SO101 当前问题解决

## 🔍 问题分析

### 问题 1: 校准错误

**错误**: `ValueError: Magnitude 6102 exceeds 2047`

**原因**: 
- 使用了新的校准ID `my_awesome_leader_arm`
- Leader arm 没有移动到中间位置
- 计算出的 offset (6102) 超出范围

**解决**: 使用已有的校准ID，不要创建新的

### 问题 2: 缺少 Gripper 电机

**错误**: `Missing motor IDs: - 6 (expected model: 777)`

**原因**: 
- Leader arm 只有 5 个电机（ID 1-5）
- 缺少 ID 6（gripper）

**可能原因**:
1. Gripper 电机未连接
2. Gripper 电机电源未连接
3. Gripper 电机 ID 不是 6
4. 硬件配置就是 5 个电机（无 gripper）

## ✅ 解决方案

### 方案 1: 使用已有的校准ID（推荐）

不要使用新的校准ID，使用已有的：

```bash
cd lerobot
source venv/bin/activate

python my_scripts/teleoperate_joint2_fix.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \  # 使用已有的ID，不要用 my_awesome_leader_arm
    --fps 30 \
    --joint2-scale 0.5 \
    --joint2-offset 90.0 \
    --joint3-scale 0.5
```

### 方案 2: 检查 Gripper 连接

如果 Leader arm 应该有 gripper，检查硬件：

1. **检查 Gripper 电机连接**
   - 确认 ID 6 电机已安装
   - 确认通信线已连接
   - 确认电源已连接

2. **检查 Gripper 电机 ID**

运行诊断脚本：

```bash
python my_scripts/diagnose_motor_issue.py --port /dev/ttyACM1
```

这会扫描所有连接的电机ID。

3. **如果 Gripper 确实不存在**

如果 Leader arm 确实没有 gripper（只有5个电机），这是正常的。但标准 SO101Leader 需要6个电机。

## 🔧 快速修复

### 步骤 1: 使用正确的校准ID

```bash
# 检查已有的校准ID
python my_scripts/check_calibration_ids.py

# 使用已有的ID
python my_scripts/teleoperate_joint2_fix.py \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \  # 不要用新的ID
    ...
```

### 步骤 2: 检查 Gripper

```bash
# 诊断电机连接
python my_scripts/diagnose_motor_issue.py --port /dev/ttyACM1
```

如果确实没有 ID 6，可能需要：
- 连接 gripper 电机
- 或者使用支持无 gripper 的配置（需要修改代码）

## 📋 当前状态

根据错误信息：
- ✅ Follower: 正常（6个电机）
- ⚠️ Leader: 只有5个电机（缺少 gripper）
- ⚠️ 使用了新的校准ID，导致校准失败

## 🎯 建议操作

1. **使用已有的校准ID**（`my_so101_leader`）
2. **检查 Gripper 连接**（如果应该有的话）
3. **如果确实没有 Gripper**，可以暂时不使用 gripper 控制
