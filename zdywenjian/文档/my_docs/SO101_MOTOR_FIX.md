# SO101 电机连接问题修复指南

## 🔍 当前问题

**Leader arm (`/dev/ttyACM1`) 缺少电机 ID 2**

### 错误信息
```
Missing motor IDs:
  - 2 (expected model: 777)

Expected: {1: 777, 2: 777, 3: 777, 4: 777, 5: 777, 6: 777}
Found:    {1: 777, 3: 777, 4: 777, 5: 777, 6: 777}
```

## 🔧 问题诊断

运行诊断脚本：

```bash
cd lerobot
source venv/bin/activate

# 扫描所有电机 ID
python my_scripts/diagnose_motor_issue.py --port=/dev/ttyACM1 --type=leader --scan

# 诊断连接问题
python my_scripts/diagnose_motor_issue.py --port=/dev/ttyACM1 --type=leader
```

## 🛠️ 解决方案

### 方案 1: 检查物理连接

**检查 ID 为 2 的电机**:
1. 确认电机已连接到总线
2. 检查电源连接
3. 检查通信线连接
4. 确认电机上电（LED 应该亮起）

### 方案 2: 检查电机 ID 配置

可能电机 ID 配置错误。运行扫描：

```bash
python my_scripts/diagnose_motor_issue.py --port=/dev/ttyACM1 --type=leader --scan
```

如果发现其他 ID（如 ID 7, 8, 9 等），可能需要：
1. 重新配置电机 ID 为 2
2. 或修改配置以匹配实际 ID

### 方案 3: 重新配置电机 ID

如果电机存在但 ID 不是 2，需要重新配置：

```bash
# 使用 lerobot-setup-motors 工具
lerobot-setup-motors \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1
```

或手动配置（需要 Feetech SDK 工具）。

### 方案 4: 检查 Follower arm

先检查 Follower arm 是否正常：

```bash
# 诊断 Follower
python my_scripts/diagnose_motor_issue.py --port=/dev/ttyACM0 --type=follower --scan
```

如果 Follower 正常（6 个电机都在），问题只在 Leader。

## 📋 检查清单

- [ ] ID 2 电机是否物理连接？
- [ ] ID 2 电机是否上电？
- [ ] 通信线是否连接正常？
- [ ] 电机 ID 是否配置为 2？
- [ ] 扫描是否发现其他 ID 的电机？

## 🔍 常见情况

### 情况 1: 电机未连接

**症状**: 扫描不到 ID 2

**解决**: 
- 检查物理连接
- 重新连接电机
- 重启电源

### 情况 2: ID 配置错误

**症状**: 扫描发现其他 ID（如 7, 8, 9），但没有 ID 2

**解决**:
- 重新配置电机 ID 为 2
- 或修改配置使用实际 ID（不推荐）

### 情况 3: 电机故障

**症状**: 电机连接但无法通信

**解决**:
- 检查电机是否损坏
- 尝试更换电机
- 检查总线是否正常

### 情况 4: 端口错误

**症状**: 连接的是 Follower 而不是 Leader

**解决**:
- 确认 `/dev/ttyACM1` 是 Leader arm
- 可能需要交换端口

## 🎯 快速修复步骤

### 步骤 1: 扫描电机

```bash
python my_scripts/diagnose_motor_issue.py --port=/dev/ttyACM1 --type=leader --scan
```

### 步骤 2: 根据结果处理

**如果找到其他 ID**:
- 可能需要重新配置电机 ID

**如果找不到电机**:
- 检查物理连接
- 检查电源
- 重启系统

**如果找到所有 6 个电机但 ID 不同**:
- 重新配置电机 ID 为 1-6

### 步骤 3: 重新校准

修复后重新校准：

```bash
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader
```

## 📝 临时解决方案

如果无法修复 ID 2，可以：

1. **检查是否交换了端口**:
   - `/dev/ttyACM0` 可能是 Leader
   - `/dev/ttyACM1` 可能是 Follower

2. **只使用 Follower**:
   - 如果 Leader 有问题，可以先只使用 Follower
   - 部署模型进行自动控制

## 🔗 参考

- [SO101 组装指南](https://huggingface.co/docs/lerobot/assemble_so101)
- [电机设置文档](https://huggingface.co/docs/lerobot/so101)
