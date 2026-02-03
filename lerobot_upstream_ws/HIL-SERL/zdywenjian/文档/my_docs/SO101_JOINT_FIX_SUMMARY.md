# SO101 关节修复总结

## ✅ 已修复的问题

### 关节2 (shoulder_lift)
- **缩放问题**：已解决（使用 0.5x 缩放）
- **偏移问题**：主臂和从臂有固定90度偏移
  - 主臂0度 → 从臂90度
  - 主臂45度 → 从臂135度  
  - 主臂90度 → 从臂180度
  - **补偿公式**：`从臂目标 = 主臂 * 0.5 - 90.0`

### 关节3 (elbow_flex)
- **缩放问题**：主臂动1倍，从臂动2倍
  - **补偿公式**：`从臂目标 = 主臂 * 0.5`

### 其他关节
- ✅ 关节1 (shoulder_pan)：正常
- ✅ 关节4-6 (wrist_flex, wrist_roll, gripper)：映射很好，无需修改

## 🚀 使用方法

### 方法1: 使用修复脚本（推荐）

```bash
cd lerobot
source venv/bin/activate

python my_scripts/teleoperate_joint2_fix.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \
    --fps 30 \
    --joint2-scale 0.5 \
    --joint2-offset 90.0 \
    --joint3-scale 0.5
```

### 方法2: 使用简化脚本

```bash
python my_scripts/simple_teleoperate.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \
    --fps 30
```

（已内置关节2和关节3的修复）

## 🔧 参数调整

如果映射仍然不准确，可以微调参数：

### 关节2 (shoulder_lift)

```bash
# 如果偏移不对，调整 offset
--joint2-offset 85.0  # 减小偏移
--joint2-offset 95.0  # 增大偏移

# 如果缩放不对，调整 scale
--joint2-scale 0.45  # 减小缩放
--joint2-scale 0.55  # 增大缩放
```

### 关节3 (elbow_flex)

```bash
# 如果缩放不对，调整 scale
--joint3-scale 0.45  # 减小缩放
--joint3-scale 0.55  # 增大缩放
```

## 📊 补偿公式总结

| 关节 | 补偿公式 | 说明 |
|------|----------|------|
| 关节1 | `原值` | 无需补偿 |
| 关节2 | `原值 * 0.5 - 90.0` | 缩放 + 偏移 |
| 关节3 | `原值 * 0.5` | 缩放 |
| 关节4-6 | `原值` | 无需补偿 |

## ⚠️ 注意事项

1. **单位**：偏移量90.0的单位取决于校准时的单位（度或归一化值）
2. **测试**：建议先测试单个关节，确认映射正确后再测试所有关节
3. **微调**：如果映射仍有偏差，可以微调参数

## 🎯 验证方法

1. **测试关节2**：
   - 将主臂移动到0度，检查从臂是否在90度
   - 将主臂移动到45度，检查从臂是否在135度
   - 将主臂移动到90度，检查从臂是否在180度

2. **测试关节3**：
   - 移动主臂关节3，检查从臂是否按0.5倍缩放

3. **测试所有关节**：
   - 缓慢移动主臂所有关节
   - 观察从臂是否同步跟随，比例是否正确
