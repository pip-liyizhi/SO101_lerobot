# Pi0.5 + SO101 部署准备完成

## ✅ 环境检查结果

所有依赖已就绪：
- ✓ PyTorch 2.11.0.dev (支持 RTX 5080 sm_120)
- ✓ LeRobot 0.4.2 + PI05Policy + SO101Follower
- ✓ 模型权重 (13.5 GB) 在 `models/pi05_base/`
- ✓ SO101 端口 `/dev/ttyACM0` 存在且可读写
- ✓ 摄像头 0 可用 (640x480)
- ✓ CLI 工具 (lerobot-record, lerobot-teleoperate, lerobot-calibrate)

## ⚠️ 重要：SO101 校准状态

**当前状态：未找到校准文件**

在启动机械臂之前，**必须先校准 SO101**。

### 校准命令（需要你同意后执行）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 校准 SO101 Follower（从臂）
lerobot-calibrate \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower
```

**注意**：
- 校准前确保机械臂处于**零位姿态**
- 校准过程中**不要移动**机械臂
- 校准完成后会保存校准文件到 `~/.lerobot/calibrations/`

## 🚀 Pi0.5 推理部署命令（需要你明确同意后执行）

以下命令会：
1. 连接 SO101 机械臂（`/dev/ttyACM0`）
2. 打开摄像头（索引 0）
3. 加载 Pi0.5 模型进行推理
4. **实时控制机械臂执行动作**

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python my_scripts/deploy_pi05_with_camera.py \
    --robot_port /dev/ttyACM0 \
    --robot_id my_so101_follower \
    --camera_index 0 \
    --task_description "Pick up the block" \
    --device cuda \
    --frequency 10.0
```

或者直接使用 `lerobot-record`：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --policy.path=models/pi05_base \
    --policy.device=cuda \
    --dataset.repo_id=temp/pi05_inference \
    --dataset.root=/tmp/pi05_inference \
    --dataset.fps=10 \
    --dataset.num_episodes=1 \
    --dataset.single_task="Pick up the block"
```

## ⚠️ 安全提示

1. **机械臂周围确保安全**：确保没有人员或障碍物
2. **紧急停止**：准备好按 `Ctrl+C` 随时停止
3. **首次运行建议**：先用较低的频率（如 `--frequency 5.0`）测试
4. **观察动作范围**：确保机械臂动作在安全范围内

## 📋 部署前检查清单

- [ ] SO101 已校准（运行校准命令）
- [ ] 机械臂周围安全，无障碍物
- [ ] 摄像头画面正常
- [ ] 已准备好紧急停止（Ctrl+C）
- [ ] **你已明确同意启动机械臂控制**

## 🎯 下一步

1. **如果你同意校准**：告诉我，我会运行校准命令
2. **如果你同意部署**：告诉我，我会运行部署命令（会实际控制机械臂）

**重要**：我不会在未经你明确同意的情况下运行任何会控制机械臂的命令。
