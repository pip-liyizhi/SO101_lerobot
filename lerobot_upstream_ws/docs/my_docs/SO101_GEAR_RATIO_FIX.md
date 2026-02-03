# SO101 减速比补偿说明

## 🔍 问题分析

### 问题 1: 卡顿问题

**现象**: 遥操作时有时会卡顿，有时正常

**原因**: 
- 频率控制不准确（显示 782 Hz，实际应该是 30 Hz）
- `precise_sleep` 可能在某些情况下失效
- 系统调度延迟

**解决**: 使用更稳定的频率控制方法

### 问题 2: 减速比不匹配

**现象**: 
- 主臂移动一半，从臂移动一圈（特别是第二个关节）
- 不同关节的映射比例不一致

**原因**: Leader 和 Follower 的减速比不同

**减速比配置**:
- **Leader (L1-L6)**:
  - L1 (shoulder_pan): 1:191
  - L2 (shoulder_lift): 1:345
  - L3 (elbow_flex): 1:191
  - L4-L6 (wrist_flex, wrist_roll, gripper): 1:147

- **Follower (F1-F6)**: 所有关节都是 1:345

## ✅ 解决方案

### 减速比补偿公式

缩放比例 = Follower减速比 / Leader减速比

各关节的缩放比例：
- **shoulder_pan (L1)**: 345/191 ≈ **1.807x** (Follower 需要转更多)
- **shoulder_lift (L2)**: 345/345 = **1.0x** (相同，无需缩放)
- **elbow_flex (L3)**: 345/191 ≈ **1.807x** (Follower 需要转更多)
- **wrist_flex (L4)**: 345/147 ≈ **2.347x** (Follower 需要转更多)
- **wrist_roll (L5)**: 345/147 ≈ **2.347x** (Follower 需要转更多)
- **gripper (L6)**: 345/147 ≈ **2.347x** (Follower 需要转更多)

### 实现方式

在发送动作到 Follower 之前，根据关节名称应用相应的缩放：

```python
compensated_action = {
    "shoulder_pan.pos": leader_action["shoulder_pan.pos"] * 1.807,
    "shoulder_lift.pos": leader_action["shoulder_lift.pos"] * 1.0,  # 无需缩放
    "elbow_flex.pos": leader_action["elbow_flex.pos"] * 1.807,
    "wrist_flex.pos": leader_action["wrist_flex.pos"] * 2.347,
    "wrist_roll.pos": leader_action["wrist_roll.pos"] * 2.347,
    "gripper.pos": leader_action["gripper.pos"] * 2.347,
}
```

## 🚀 使用方法

### 使用带减速比补偿的脚本

```bash
cd lerobot
source venv/bin/activate

python my_scripts/teleoperate_with_gear_ratio.py \
    --follower-port /dev/ttyACM0 \
    --leader-port /dev/ttyACM1 \
    --follower-id my_so101_follower \
    --leader-id my_so101_leader \
    --fps 30
```

### 参数说明

- `--follower-port`: Follower 串口路径
- `--leader-port`: Leader 串口路径
- `--follower-id`: Follower 校准 ID
- `--leader-id`: Leader 校准 ID
- `--fps`: 控制频率（推荐 30 Hz）

## 📊 预期效果

使用减速比补偿后：

1. **shoulder_pan (L1)**: 主臂移动 1 度，从臂移动 1.807 度
2. **shoulder_lift (L2)**: 主臂移动 1 度，从臂移动 1 度（1:1 映射）
3. **elbow_flex (L3)**: 主臂移动 1 度，从臂移动 1.807 度
4. **wrist_flex (L4)**: 主臂移动 1 度，从臂移动 2.347 度
5. **wrist_roll (L5)**: 主臂移动 1 度，从臂移动 2.347 度
6. **gripper (L6)**: 主臂移动 1 度，从臂移动 2.347 度

## 🔧 调整缩放比例

如果发现某个关节的映射仍然不准确，可以微调缩放比例：

编辑 `scripts/teleoperate_with_gear_ratio.py`，修改 `GEAR_RATIO_SCALES` 字典：

```python
GEAR_RATIO_SCALES = {
    "shoulder_pan": 1.807,    # 可以微调
    "shoulder_lift": 1.0,     # 通常不需要调整
    "elbow_flex": 1.807,      # 可以微调
    "wrist_flex": 2.347,      # 可以微调
    "wrist_roll": 2.347,      # 可以微调
    "gripper": 2.347,         # 可以微调
}
```

## ⚠️ 注意事项

1. **校准重要性**: 确保 Leader 和 Follower 都已正确校准
2. **动作范围**: 缩放后的动作可能超出 Follower 的运动范围，系统会自动限幅
3. **频率控制**: 如果仍然卡顿，可以降低频率到 20 Hz
4. **测试建议**: 先测试单个关节，确认缩放比例正确后再测试所有关节

## 📝 验证方法

1. **测试单个关节**:
   - 只移动 Leader 的某个关节（如 shoulder_lift）
   - 观察 Follower 的对应关节是否按正确比例移动

2. **测试所有关节**:
   - 缓慢移动 Leader 的所有关节
   - 观察 Follower 是否同步跟随，比例是否正确

3. **微调**:
   - 如果某个关节比例不对，调整对应的缩放值
   - 重新测试直到满意

## 🎯 下一步

1. 使用新脚本测试遥操作
2. 观察各关节的映射是否准确
3. 如有需要，微调缩放比例
4. 记录最终的工作参数
