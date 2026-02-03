# Lerobot-Teleoperate 校准提示说明

## 问题说明

当你运行 `lerobot-teleoperate` 命令时，如果看到以下提示：

```
Mismatch between calibration values in the motor and the calibration file or no calibration file found
Press ENTER to use provided calibration file associated with the id my_awesome_leader_arm, or type 'c' and press ENTER to run calibration:
```

这表示系统检测到了校准值不匹配的情况。

## 原因

LeRobot 会检查电机中存储的校准值与校准文件中记录的校准值是否一致。出现此提示的可能原因：

1. **校准文件不存在**：首次使用该 ID（如 `my_awesome_leader_arm`）
2. **校准值不匹配**：电机中的校准值与校准文件中的值不一致（可能更换了电机或重新校准过）

## 解决方案

### 选项 1：使用现有校准文件（推荐）

如果校准文件存在且你确认它是正确的：
- **直接按 ENTER**
- 系统会将校准文件中的值写入电机

**何时使用**：
- 校准文件是正确的（之前成功校准过）
- 电机被重置或更换后需要恢复校准

### 选项 2：重新校准

如果需要重新校准：
- **输入 `c`，然后按 ENTER**
- 系统会运行完整的校准流程

**何时使用**：
- 首次使用该 ID
- 校准文件已过时或不正确
- 电机位置发生变化

## 命令解析

你运行的命令：

```bash
lerobot-teleoperate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_awesome_follower_arm \
    --teleop.type=so101_leader \
    --teleop.port=/dev/ttyACM1 \
    --teleop.id=my_awesome_leader_arm
```

**参数说明**：
- `--robot.type=so101_follower`：从臂类型
- `--robot.port=/dev/ttyACM0`：从臂串口
- `--robot.id=my_awesome_follower_arm`：从臂校准 ID
- `--teleop.type=so101_leader`：主臂（遥操作器）类型
- `--teleop.port=/dev/ttyACM1`：主臂串口
- `--teleop.id=my_awesome_leader_arm`：主臂校准 ID

**注意**：提示是针对主臂（leader）的校准检查。

## 校准文件位置

校准文件存储在：
```
~/.cache/huggingface/lerobot/calibration/
├── robots/
│   └── so101_follower/
│       └── {robot_id}.json
└── teleoperators/
    └── so101_leader/
        └── {teleop_id}.json
```

## 推荐做法

1. **首次使用**：选择 `c` 运行校准
2. **后续使用**：如果校准正确，直接按 ENTER 使用现有校准文件
3. **更换硬件后**：必须重新校准（选择 `c`）

## 查看现有校准文件

```bash
# 查看从臂校准文件
ls ~/.cache/huggingface/lerobot/calibration/robots/so101_follower/

# 查看主臂校准文件
ls ~/.cache/huggingface/lerobot/calibration/teleoperators/so101_leader/
```

## 常见问题

**Q: 我应该选择哪个选项？**  
A: 如果是首次使用 `my_awesome_leader_arm`，选择 `c` 重新校准。如果之前已经成功校准过且电机位置未变，按 ENTER 使用现有校准文件。

**Q: 使用错误校准会怎样？**  
A: 会导致关节映射错误、运动范围异常或超出限制等问题。

**Q: 我可以跳过校准吗？**  
A: 不建议。LeRobot 需要校准值来正确映射关节位置。

## 手动校准命令

如果需要手动校准主臂：

```bash
lerobot-calibrate \
    --robot.type=so101_leader \
    --robot.port=/dev/ttyACM1 \
    --robot.id=my_awesome_leader_arm
```

同样，校准从臂：

```bash
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_awesome_follower_arm
```
