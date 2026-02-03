# SO101 Leader 校准错误修复指南

## 🔍 错误分析

**错误信息**: `ValueError: Magnitude 2206 exceeds 2047 (max for sign_bit_index=11)`

**原因**: 
- 校准过程中，系统计算 homing offset 时发现某个关节的 offset 值（2206）超过了 sign-magnitude 编码的最大值（2047）
- 这通常发生在：
  1. **提示"移动到中间位置"后，关节被移动到了超出范围的位置**
  2. 或者关节原本就距离中间位置太远

**工作原理**:
- 校准需要将机器人移动到**运动范围的中间位置**
- 系统计算 `offset = 当前位置 - 2047`（半圈位置）
- 如果当前位置距离中间位置太远，offset 会超过 ±2047 的限制
- **重要**: 在提示"移动到中间位置"时，应该**轻微调整**，而不是大幅移动

## ✅ 解决方案

### 步骤 1: 检查当前位置

运行诊断脚本检查当前位置：

```bash
cd lerobot
source venv/bin/activate

python my_scripts/check_calibration_position.py --port /dev/ttyACM1
```

脚本会显示：
- 每个关节的当前位置
- 计算出的 offset 值
- 哪些关节需要调整
- 建议的目标位置

### 步骤 2: 手动调整位置

根据诊断结果，手动移动 Leader arm：

1. **确保扭矩已禁用**（脚本会自动禁用）
2. **逐个移动关节到中间位置**：
   - 每个关节应该大约在运动范围的中间
   - 目标位置应该是 ~2047（12-bit 编码器的半圈）
   - **重要**: 如果 offset 已经是正数，不要继续增大位置；如果是负数，不要继续减小位置
3. **重新运行诊断脚本**确认位置正确

**关键提示**: 
- 如果 offset 接近 ±2047，只需要**轻微调整**即可
- 不要大幅移动关节，否则可能超出范围

### 步骤 3: 重新校准

当所有关节显示 "✓ 正常" 后，运行校准：

```bash
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

**校准过程中的注意事项**:
1. 当提示 "Move ... to the middle of its range of motion and press ENTER" 时：
   - **不要大幅移动关节**
   - 如果当前位置已经接近中间（offset 在 ±1500 以内），**直接按 ENTER**
   - 如果确实需要调整，**只做轻微调整**
2. 如果出现 offset 超出范围的错误：
   - 停止校准
   - 重新运行诊断脚本检查位置
   - 根据诊断结果调整位置
   - 再次尝试校准

## 📋 详细说明

### 什么是"中间位置"？

- **12-bit 编码器**的范围是 0-4095
- **中间位置**是 2047（半圈）
- 校准时会计算 `offset = 当前位置 - 2047`
- 这个 offset 必须满足 `-2047 ≤ offset ≤ 2047`

### 为什么需要中间位置？

校准的目的是：
1. 将当前位置设置为"零位"（通过 homing offset）
2. 记录运动范围（min/max）
3. 建立位置映射关系

如果当前位置太偏，计算出的 offset 会超出编码范围，导致错误。

## 🔧 快速修复流程

```bash
# 1. 检查位置
python my_scripts/check_calibration_position.py --port /dev/ttyACM1

# 2. 根据提示调整位置（手动移动关节）

# 3. 再次检查
python my_scripts/check_calibration_position.py --port /dev/ttyACM1

# 4. 如果都正常，运行校准
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

## ⚠️ 注意事项

1. **扭矩必须禁用**: 校准前会自动禁用扭矩，可以手动移动关节
2. **缓慢移动**: 手动移动时要缓慢，避免损坏机械结构
3. **保持稳定**: 校准过程中不要移动机器人
4. **使用相同 ID**: 后续操作必须使用相同的 `--teleop.id`

## 🎯 预期结果

校准成功后，你会看到：
- ✓ 校准文件已保存到 `~/.lerobot/calibrations/`
- ✓ 可以开始遥操作测试
