# 校准 ID 详解

## 📖 什么是校准 ID？

**校准 ID** 是一个**唯一标识符**，用于标识和区分不同的机器人或遥操作设备的校准配置。

### 简单理解

- **校准 ID** = 给机器人起的"名字"
- 每个机器人/设备可以有自己独特的校准配置
- 通过 ID 来区分和加载对应的校准文件

## 🎯 为什么需要校准 ID？

### 1. 支持多个设备

如果你有多个 SO101 机器人或 Leader arm，每个设备可能有：
- 不同的机械特性
- 不同的运动范围
- 不同的零点偏移

通过使用不同的 ID，可以为每个设备保存独立的校准配置。

### 2. 校准文件管理

校准 ID 用于：
- **生成校准文件名**: `{id}.json`
- **存储位置**: `~/.lerobot/calibrations/so101_leader/{id}.json`
- **加载校准**: 根据 ID 加载对应的校准文件

## 📁 校准文件存储位置

### Leader (遥操作设备)

```
~/.lerobot/calibrations/teleoperators/so101_leader/
├── my_so101_leader.json      # ID: my_so101_leader
├── leader_1.json             # ID: leader_1
└── blue_leader.json          # ID: blue_leader
```

### Follower (机器人)

```
~/.lerobot/calibrations/robots/so101_follower/
├── my_so101_follower.json    # ID: my_so101_follower
├── follower_1.json           # ID: follower_1
└── black_follower.json       # ID: black_follower
```

## 🔍 如何查看现有的校准 ID？

### 方法 1: 查看校准文件

```bash
# 查看 Leader 校准
ls ~/.lerobot/calibrations/teleoperators/so101_leader/

# 查看 Follower 校准
ls ~/.lerobot/calibrations/robots/so101_follower/
```

### 方法 2: 使用 Python 脚本

```bash
cd lerobot
source venv/bin/activate
python -c "
from pathlib import Path
from lerobot.utils.constants import HF_LEROBOT_CALIBRATION, TELEOPERATORS, ROBOTS

# Leader 校准
leader_dir = HF_LEROBOT_CALIBRATION / TELEOPERATORS / 'so101_leader'
leader_files = list(leader_dir.glob('*.json')) if leader_dir.exists() else []
print('Leader 校准 ID:')
for f in leader_files:
    print(f'  - {f.stem}')

# Follower 校准
follower_dir = HF_LEROBOT_CALIBRATION / ROBOTS / 'so101_follower'
follower_files = list(follower_dir.glob('*.json')) if follower_dir.exists() else []
print('\nFollower 校准 ID:')
for f in follower_files:
    print(f'  - {f.stem}')
"
```

## 📝 如何使用校准 ID？

### 1. 校准时指定 ID

```bash
# 校准 Follower
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower    # ← 这里指定 ID

# 校准 Leader
lerobot-calibrate \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader      # ← 这里指定 ID
```

### 2. 使用时必须匹配 ID

**重要**: 所有后续操作必须使用**相同的 ID**！

```bash
# ✅ 正确：使用相同的 ID
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \      # ← 与校准时的 ID 一致
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_so101_leader         # ← 与校准时的 ID 一致

# ❌ 错误：ID 不匹配
lerobot-teleoperate \
    --robot.id=different_id \            # ← 错误！找不到校准文件
    --teleop.id=another_id               # ← 错误！找不到校准文件
```

## 🎨 如何选择校准 ID？

### 建议的命名方式

1. **描述性命名**:
   ```bash
   --robot.id=so101_follower_black      # 黑色 Follower
   --teleop.id=so101_leader_blue       # 蓝色 Leader
   ```

2. **编号命名**:
   ```bash
   --robot.id=follower_1
   --teleop.id=leader_1
   ```

3. **位置命名**:
   ```bash
   --robot.id=lab_robot_1
   --teleop.id=desk_leader
   ```

4. **默认命名**（简单场景）:
   ```bash
   --robot.id=my_so101_follower
   --teleop.id=my_so101_leader
   ```

### 命名规则

- ✅ 可以使用字母、数字、下划线
- ✅ 建议使用小写字母
- ✅ 避免使用特殊字符（空格、中文等）
- ✅ 保持简洁但有意义

## ⚠️ 常见错误

### 错误 1: ID 不匹配

**症状**: 
```
Calibration file not found: ~/.lerobot/calibrations/.../wrong_id.json
```

**原因**: 使用了与校准时不匹配的 ID

**解决**: 使用正确的 ID，或重新校准

### 错误 2: 忘记指定 ID

**症状**: 使用默认 ID，但找不到校准文件

**解决**: 明确指定 ID，确保与校准时一致

### 错误 3: 多个设备使用相同 ID

**症状**: 不同设备的校准互相覆盖

**解决**: 为每个设备使用不同的 ID

## 🔧 实际示例

### 场景 1: 单个设备

```bash
# 校准
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_robot

# 使用（必须使用相同 ID）
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_robot \              # ← 相同 ID
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_leader               # ← 相同 ID
```

### 场景 2: 多个设备

```bash
# 设备 1
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=robot_1

# 设备 2
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM2 \
    --robot.id=robot_2

# 使用时选择对应的 ID
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=robot_1                  # ← 使用设备 1 的 ID
```

## 📋 总结

| 项目 | 说明 |
|------|------|
| **定义** | 唯一标识符，用于区分不同的校准配置 |
| **用途** | 生成和加载校准文件名 |
| **位置** | `~/.lerobot/calibrations/.../{id}.json` |
| **要求** | 校准和使用时必须使用相同的 ID |
| **命名** | 建议使用描述性、有意义的名称 |

## 🎯 快速检查

运行以下命令检查你的校准 ID：

```bash
cd lerobot
source venv/bin/activate

# 检查 Leader 校准
echo "=== Leader 校准 ==="
ls -1 ~/.lerobot/calibrations/teleoperators/so101_leader/*.json 2>/dev/null | xargs -n1 basename -s .json || echo "无 Leader 校准"

# 检查 Follower 校准
echo -e "\n=== Follower 校准 ==="
ls -1 ~/.lerobot/calibrations/robots/so101_follower/*.json 2>/dev/null | xargs -n1 basename -s .json || echo "无 Follower 校准"
```
