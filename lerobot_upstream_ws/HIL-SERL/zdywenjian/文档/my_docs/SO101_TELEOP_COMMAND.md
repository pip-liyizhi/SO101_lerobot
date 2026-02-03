# SO101 遥操作命令

## ✅ 正确的命令

**不要**在命令行中使用注释（`#`），bash 会把它后面的内容当作注释，导致参数解析错误。

### 正确的命令格式：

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

### 或者一行命令（更简单）：

```bash
cd lerobot && source venv/bin/activate && python my_scripts/teleoperate_joint2_fix.py --follower-port /dev/ttyACM0 --leader-port /dev/ttyACM1 --follower-id my_so101_follower --leader-id my_so101_leader --fps 30 --joint2-scale 0.5 --joint2-offset 90.0 --joint3-scale 0.5
```

## ❌ 错误的命令格式

**不要这样做**（包含注释）：

```bash
# ❌ 错误：不要在命令行中使用注释
python my_scripts/teleoperate_joint2_fix.py \
    --leader-id my_so101_leader \  # ← 这会导致错误
    --fps 30
```

## 📝 参数说明

- `--follower-port`: Follower 端口（默认 `/dev/ttyACM0`）
- `--leader-port`: Leader 端口（默认 `/dev/ttyACM1`）
- `--follower-id`: Follower 校准 ID（使用已有的 `my_so101_follower`）
- `--leader-id`: Leader 校准 ID（使用已有的 `my_so101_leader`）
- `--fps`: 控制频率，默认 30 Hz
- `--joint2-scale`: 关节2缩放比例，默认 0.5
- `--joint2-offset`: 关节2偏移量，默认 90.0
- `--joint3-scale`: 关节3缩放比例，默认 0.5

## 💡 提示

如果需要在命令中添加注释，可以：

1. **在命令前添加注释行**：
   ```bash
   # 使用已有的校准ID
   python my_scripts/teleoperate_joint2_fix.py --leader-id my_so101_leader ...
   ```

2. **或者使用环境变量**：
   ```bash
   LEADER_ID="my_so101_leader"  # 注释在这里
   python my_scripts/teleoperate_joint2_fix.py --leader-id "$LEADER_ID" ...
   ```
