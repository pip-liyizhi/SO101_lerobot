# SO101 第二个关节修复说明

## 🔍 问题分析

根据你的反馈：

1. **原始代码** (`simple_teleoperate.py`) 运行时：
   - ✅ 末端三个关节（4,5,6）映射很好
   - ❌ 第二个关节（shoulder_lift）有问题：主臂移动一半，从臂移动一圈

2. **新代码** (`teleoperate_with_gear_ratio.py`) 的问题：
   - ❌ 非常卡顿，3秒才动一次
   - ❌ ID 2和3号电机根本不动

## ✅ 解决方案

### 方案：只修复第二个关节

保持原始代码结构，只对第二个关节（shoulder_lift）做补偿：

```bash
cd lerobot
source venv/bin/activate

python my_scripts/teleoperate_joint2_fix.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \
    --fps 30 \
    --joint2-scale 0.5
```

### 参数说明

- `--joint2-scale`: 第二个关节的缩放比例
  - 默认 `0.5`（如果主臂移动一半，从臂移动一圈）
  - 如果仍然不对，可以调整这个值：
    - 如果从臂转得还是太多：减小（如 `0.4`, `0.3`）
    - 如果从臂转得太少：增大（如 `0.6`, `0.7`）

## 🔧 调整缩放比例

如果第二个关节的映射仍然不准确，可以尝试不同的缩放值：

```bash
# 如果从臂转得还是太多，减小缩放
python my_scripts/teleoperate_joint2_fix.py \
    --joint2-scale 0.4 \
    ...

# 如果从臂转得太少，增大缩放
python my_scripts/teleoperate_joint2_fix.py \
    --joint2-scale 0.6 \
    ...
```

## 📊 为什么只修复第二个关节？

根据你的反馈：
- ✅ **末端三个关节（4,5,6）映射很好** - 不需要修改
- ✅ **其他关节可能也正常** - 不需要修改
- ❌ **只有第二个关节有问题** - 只需要修复这个

所以采用**最小修改原则**，只对第二个关节做补偿。

## 🎯 关于减速比

虽然理论上 L2 和 F2 都是 1:345，但实际硬件可能有差异：
- 机械装配差异
- 校准时的姿态差异
- 实际减速比可能略有不同

所以需要通过实际测试来调整缩放比例，而不是直接计算理论值。

## ⚠️ 注意事项

1. **保持原始代码结构**：使用 `precise_sleep`，保持与原始代码一致
2. **只修改第二个关节**：其他关节保持原样
3. **可调整缩放**：如果 0.5 不对，可以调整 `--joint2-scale` 参数
4. **测试建议**：先测试第二个关节，确认映射正确后再测试所有关节

## 📝 如果 ID 2 和 3 仍然不动

如果使用新脚本后，ID 2 和 3 仍然不动，可能的原因：

1. **缩放后的值超出范围**：检查缩放后的值是否在有效范围内
2. **校准问题**：可能需要重新校准
3. **硬件问题**：检查电机连接

可以运行诊断脚本检查：

```bash
python my_scripts/test_follower_connection.py --port /dev/ttyACM0
```
