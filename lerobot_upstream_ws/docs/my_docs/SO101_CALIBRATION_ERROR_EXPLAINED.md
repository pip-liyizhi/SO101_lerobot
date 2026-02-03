# SO101 校准错误详解

## 🔍 错误信息

```
ValueError: Magnitude 6106 exceeds 2047 (max for sign_bit_index=11)
```

## 📖 错误原因

### 1. 什么是 Homing Offset？

Homing Offset 是一个校准参数，用于将电机的当前位置设置为"零点"（半圈位置，即 2047）。

**工作原理**：
- 电机编码器是 12-bit，范围是 0-4095
- 半圈位置是 2047（4095 / 2）
- 校准算法计算：`offset = 当前位置 - 2047`
- 然后将这个 offset 写入电机的 `Homing_Offset` 寄存器

### 2. 为什么会出现这个错误？

**问题**：计算出的 offset (6106) 超出了允许的最大值 (2047)

**原因**：
- Leader arm **没有移动到中间位置**
- 某个关节的当前位置距离半圈位置 (2047) 太远
- 计算出的 offset = `当前位置 - 2047` = 6106
- 但 sign-magnitude 编码的最大值是 2047

**示例**：
```
如果关节当前位置 = 8153
offset = 8153 - 2047 = 6106
但最大允许 offset = 2047
所以 6106 > 2047 → 错误！
```

### 3. Sign-Magnitude 编码限制

Feetech 电机使用 **sign-magnitude** 编码来存储 offset：
- 使用 11 位存储数值大小（magnitude）
- 1 位存储符号（sign）
- 最大数值 = 2^11 - 1 = 2047

所以 offset 的范围是：**-2047 到 +2047**

## ✅ 解决方案

### 方案 1: 使用已有的校准ID（推荐）

**最简单的方法**：不要创建新的校准ID，使用已有的：

```bash
# 使用已有的校准ID
python my_scripts/teleoperate_joint2_fix.py \
    --leader-id my_so101_leader \  # 使用已有的ID
    ...
```

### 方案 2: 正确校准新ID

如果确实需要新的校准ID，必须：

1. **将 Leader arm 移动到中间位置**
   - 每个关节应该大约在运动范围的中间
   - 目标位置应该是 ~2047（半圈）

2. **检查当前位置**

运行检查脚本：

```bash
python my_scripts/check_calibration_position.py \
    --port /dev/ttyACM1 \
    --id my_awesome_leader_arm
```

这会显示：
- 每个关节的当前位置
- 计算出的 offset
- 是否超出范围
- 建议的目标位置

3. **调整位置**

根据检查结果，手动移动 Leader arm：
- 如果 offset 为正（当前位置 > 2047），需要**减小**关节角度
- 如果 offset 为负（当前位置 < 2047），需要**增大**关节角度

4. **重新校准**

当所有关节显示 "✓ 正常" 后，再运行校准：

```bash
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_awesome_leader_arm
```

## 📊 位置检查示例

运行 `check_calibration_position.py` 会显示：

```
关节            | 当前位置 | 计算Offset | 最大Offset | 状态
------------------------------------------------------------
shoulder_pan    |     8153 |       6106 |       2047 | ✗ 超出范围
shoulder_lift   |     2100 |         53 |       2047 | ✓ 正常
elbow_flex      |     1950 |        -97 |       2047 | ✓ 正常
...
```

**问题关节**：`shoulder_pan` 当前位置 8153，计算出的 offset 是 6106，超出范围。

**修复**：需要将 `shoulder_pan` 移动到 ~2047 附近（减小约 6106 个编码器单位）。

## 💡 重要提示

1. **校准前必须将 arm 移动到中间位置**
   - 这是校准成功的关键
   - 不要跳过这一步

2. **使用已有的校准ID更简单**
   - 如果已有校准文件，直接使用
   - 不需要重新校准

3. **检查位置脚本很有用**
   - 运行 `check_calibration_position.py` 查看当前位置
   - 根据建议调整位置

## 🔧 快速修复

**立即解决方案**：

```bash
# 1. 检查已有的校准ID
python my_scripts/check_calibration_ids.py

# 2. 使用已有的ID运行遥操作
python my_scripts/teleoperate_joint2_fix.py \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \  # 使用已有的ID
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --fps 30 \
    --joint2-scale 0.5 \
    --joint2-offset 90.0 \
    --joint3-scale 0.5
```

**如果需要新ID**：

```bash
# 1. 检查当前位置
python my_scripts/check_calibration_position.py \
    --port /dev/ttyACM1 \
    --id my_awesome_leader_arm

# 2. 根据建议调整 Leader arm 位置

# 3. 重新检查位置
python my_scripts/check_calibration_position.py \
    --port /dev/ttyACM1 \
    --id my_awesome_leader_arm

# 4. 当所有关节显示 "✓ 正常" 后，运行校准
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_awesome_leader_arm
```
