# SO101 平台纠正检查清单

基于 LeRobot 的 SO101 arm 平台配置纠正指南。

## ✅ 快速诊断

运行诊断脚本检查当前状态：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/check_so101_platform.py
```

## 📋 纠正检查清单

### 1. 硬件连接检查

- [ ] **USB 转串口适配器已连接**
  ```bash
  ls -l /dev/ttyUSB* /dev/ttyACM*
  ```
  应该看到至少 2 个设备（Leader 和 Follower）

- [ ] **电源已正确连接**
  - Leader: 5V 或 7.4V
  - Follower: 5V (标准) 或 12V (Pro)

- [ ] **所有电机已连接**
  - 每个 arm 6 个关节
  - 电机 ID 为 1-6

### 2. 软件配置检查

- [ ] **串口权限正确**
  ```bash
  # 检查权限
  ls -l /dev/ttyUSB0
  
  # 如果权限不足，添加用户到 dialout 组
  sudo usermod -a -G dialout $USER
  # 然后重新登录
  ```

- [ ] **SO101 模块可用**
  ```bash
  python -c "from lerobot.robots.so101_follower import SO101Follower; print('OK')"
  python -c "from lerobot.teleoperators.so101_leader import SO101Leader; print('OK')"
  ```

- [ ] **端口号已确认**
  ```bash
  # 查找电机总线端口
  lerobot-find-motors-bus-port
  # 或手动检查
  python my_scripts/setup_so101.py --auto-detect
  ```

### 3. 校准检查

- [ ] **Follower 已校准**
  ```bash
  lerobot-calibrate \
      --robot.type=so101_follower \
      --robot.port=/dev/ttyUSB0 \
      --robot.id=my_so101_follower
  ```
  
  **纠正要点**:
  - 确保机器人处于零位姿态
  - 使用唯一的 ID（避免冲突）
  - 保存校准 ID，后续操作必须使用相同 ID

- [ ] **Leader 已校准**
  ```bash
  lerobot-calibrate \
      --teleop.type=so101_leader \
      --teleop.port=/dev/ttyUSB1 \
      --teleop.id=my_so101_leader
  ```

- [ ] **校准文件存在**
  ```bash
  ls ~/.lerobot/calibrations/*so101*
  ```

### 4. 功能测试

- [ ] **遥操作测试通过**
  ```bash
  lerobot-teleoperate \
      --robot.type=so101_follower \
      --robot.port=/dev/ttyUSB0 \
      --robot.id=my_so101_follower \
      --teleop.type=so101_leader \
      --teleop.port=/dev/ttyUSB1 \
      --teleop.id=my_so101_leader
  ```
  
  **纠正要点**:
  - Leader 移动时 Follower 应该同步跟随
  - 如果动作相反，检查关节顺序
  - 如果无响应，检查端口和校准 ID

### 5. 模型部署准备

- [ ] **摄像头配置**（如需要）
  ```bash
  # 检查摄像头
  python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'Failed')"
  ```
  
  **纠正要点**:
  - 摄像头名称必须与训练时一致
  - 分辨率建议 640x480 或 1280x720
  - FPS 建议 30

- [ ] **动作范围检查**
  - 确认关节限制正确
  - 检查 `max_relative_target` 设置
  - 确保不会超出物理限制

## 🔧 常见问题纠正

### 问题 1: 端口识别错误

**症状**: 找不到设备或权限错误

**纠正**:
```bash
# 1. 检查设备
lsusb | grep -i "serial\|ch340\|ch341"

# 2. 加载驱动（如果需要）
sudo modprobe ch341

# 3. 检查设备
ls -l /dev/ttyUSB*

# 4. 设置权限
sudo chmod 666 /dev/ttyUSB0
sudo chmod 666 /dev/ttyUSB1
```

### 问题 2: 校准 ID 不匹配

**症状**: 运行时提示找不到校准文件

**纠正**:
- 确保所有命令使用相同的 `--robot.id` 和 `--teleop.id`
- 检查校准文件: `~/.lerobot/calibrations/`
- 如果 ID 不同，重新校准或重命名校准文件

### 问题 3: 动作不匹配

**症状**: Leader 和 Follower 动作不一致

**纠正**:
1. 重新校准，确保在相同姿态下校准
2. 检查关节顺序是否正确
3. 验证电机 ID 映射

### 问题 4: 模型推理异常

**症状**: 部署模型后动作怪异

**纠正**:
1. **检查摄像头名称**: 必须与训练时一致
2. **检查关节顺序**: 确保与训练数据一致
3. **检查动作范围**: 确保在合理范围内
4. **检查单位**: `use_degrees` 设置必须一致

### 问题 5: 通信延迟

**症状**: 响应慢或卡顿

**纠正**:
1. 检查波特率（默认 1000000）
2. 检查 USB 线质量
3. 减少控制频率
4. 检查系统负载

## 📝 配置模板

使用生成的配置模板：

```bash
python my_scripts/setup_so101.py \
    --follower-port=/dev/ttyUSB0 \
    --leader-port=/dev/ttyUSB1 \
    --follower-id=my_so101_follower \
    --leader-id=my_so101_leader
```

这会生成 `so101_config.yaml` 和 `so101_commands.sh`。

## 🎯 验证步骤

完成纠正后，按顺序验证：

1. **硬件连接** ✓
2. **端口识别** ✓
3. **校准完成** ✓
4. **遥操作测试** ✓
5. **模型部署** ✓

## 📚 参考文档

- [SO101 设置指南](./SO101_SETUP_GUIDE.md)
- [LeRobot SO101 文档](https://huggingface.co/docs/lerobot/so101)
- [硬件集成指南](https://huggingface.co/docs/lerobot/en/integrate_hardware)

---

**运行诊断**: `python my_scripts/check_so101_platform.py`
