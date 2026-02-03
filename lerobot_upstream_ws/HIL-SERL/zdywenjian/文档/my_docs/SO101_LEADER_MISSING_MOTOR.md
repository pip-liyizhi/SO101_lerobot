# Leader Arm 缺少电机 ID 2 - 修复指南

## 🔍 问题诊断

**错误信息**:
```
Missing motor IDs:
  - 2 (expected model: 777)

Expected: {1: 777, 2: 777, 3: 777, 4: 777, 5: 777, 6: 777}
Found:    {1: 777, 3: 777, 4: 777, 5: 777, 6: 777}
```

**分析**:
- Leader arm 应该有 6 个电机（ID: 1-6）
- 实际只找到了 5 个（缺少 ID 2）
- 找到的电机: ID 1, 3, 4, 5, 6

## 🔧 解决方案

### 方案 1: 检查物理连接（最重要）

**立即检查**:
1. ✅ **检查 ID 2 电机是否已连接**
   - 查看 Leader arm 的第二个关节（通常是 shoulder_lift）
   - 确认电机已固定在机械结构上
   - 确认电机的通信线已连接到总线

2. ✅ **检查电源**
   - 确认 ID 2 电机已上电
   - 检查电机 LED 是否亮起（如果有）
   - 检查电源线连接

3. ✅ **检查总线连接**
   - 确认所有电机都在同一条总线上
   - 检查总线连接顺序是否正确
   - 检查是否有断线

### 方案 2: 交换端口测试

可能是端口识别错误：

```bash
# 测试：假设 Leader 和 Follower 端口交换了
# 尝试用 /dev/ttyACM0 作为 Leader
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM0 \
    --teleop.id=test_leader
```

如果 `/dev/ttyACM0` 有 6 个电机，说明端口交换了。

### 方案 3: 重新配置电机 ID

如果电机存在但 ID 不是 2：

1. **使用 lerobot-setup-motors 工具**:
```bash
lerobot-setup-motors \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1
```

2. **手动配置**（需要 Feetech SDK）:
   - 找到实际的电机（可能是其他 ID）
   - 将其 ID 配置为 2

### 方案 4: 检查是否是 Follower

先检查 Follower arm 的连接：

```bash
# 检查 Follower 是否有 6 个电机
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=check_follower
```

如果 Follower 有 6 个电机，说明硬件正常，问题只在 Leader。

## 🎯 快速诊断步骤

### 步骤 1: 物理检查

1. **目视检查** Leader arm 的 6 个关节：
   - 关节 1 (shoulder_pan) - 应该有电机 ID 1 ✓
   - 关节 2 (shoulder_lift) - 应该有电机 ID 2 ✗ **缺失**
   - 关节 3 (elbow) - 应该有电机 ID 3 ✓
   - 关节 4 (wrist_1) - 应该有电机 ID 4 ✓
   - 关节 5 (wrist_2) - 应该有电机 ID 5 ✓
   - 关节 6 (gripper) - 应该有电机 ID 6 ✓

2. **检查第二个关节的电机**:
   - 是否已安装？
   - 通信线是否连接？
   - 电源是否连接？

### 步骤 2: 端口交换测试

```bash
# 测试：交换端口
# Leader 可能在 /dev/ttyACM0
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM0 \
    --teleop.id=test_leader_swap
```

### 步骤 3: 检查 Follower

```bash
# 确认 Follower 正常
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=check_follower
```

## 📋 根据检查结果处理

### 情况 A: 电机未连接

**症状**: 物理检查发现 ID 2 电机未连接

**解决**:
1. 连接电机到总线
2. 连接电源
3. 重新测试

### 情况 B: 电机故障

**症状**: 电机已连接但无法通信

**解决**:
1. 检查电机是否损坏
2. 尝试更换电机
3. 检查总线是否正常

### 情况 C: ID 配置错误

**症状**: 扫描发现其他 ID（如 7, 8, 9），但没有 ID 2

**解决**:
1. 重新配置电机 ID 为 2
2. 使用 lerobot-setup-motors 工具

### 情况 D: 端口错误

**症状**: 交换端口后找到 6 个电机

**解决**:
- 更新配置，使用正确的端口映射
- Follower: `/dev/ttyACM1`
- Leader: `/dev/ttyACM0`

## ⚡ 临时方案

如果无法立即修复，可以：

1. **先使用 Follower 进行测试**:
   ```bash
   # 使用模型控制 Follower
   lerobot-record \
       --robot.type=so101_follower \
       --robot.port=/dev/ttyACM0 \
       --robot.id=my_so101_follower \
       --control.policy.path=lerobot/pi05_base
   ```

2. **修复 Leader 后再进行遥操作**

## 🔍 下一步

1. **立即检查**: ID 2 电机的物理连接
2. **测试端口**: 尝试交换端口
3. **运行诊断**: 使用诊断脚本检查
4. **修复后**: 重新运行校准

## 📞 需要帮助？

如果问题持续，请提供：
1. 物理检查结果（电机是否连接）
2. 端口交换测试结果
3. Follower arm 的连接状态
4. 具体的错误信息
