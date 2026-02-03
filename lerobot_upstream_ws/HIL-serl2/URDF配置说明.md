# SO-101 URDF 文件配置说明

## 概述

HIL-serl2 策略输出的是**末端笛卡尔空间位姿增量**（Delta Pose），而不是关节位置。要将这些增量转换为关节位置，需要配置逆运动学（IK）解算器。

## URDF 文件获取

### 方法 1：从 LeRobot GitHub 仓库获取（推荐）

SO-101 使用 SO-100 的 URDF 文件（两者运动学结构相同）。

1. 访问 LeRobot GitHub 仓库：
   ```bash
   git clone https://github.com/huggingface/lerobot.git
   ```

2. 查找 URDF 文件：
   ```bash
   find lerobot -name "so100.urdf" -type f
   ```

3. 常见路径：
   - `lerobot/common/robot_devices/robots/so100.urdf`
   - `lerobot/common/assets/urdf/so100/so100.urdf`
   - `lerobot/lerobot/common/robot_devices/robots/so100.urdf`

4. 复制到项目目录：
   ```bash
   cp <找到的路径>/so100.urdf lerobot_upstream_ws/HIL-serl2/assets/so100.urdf
   ```

### 方法 2：从 SO-100 官方资源获取

如果你有 SO-100 的官方文档或资源包，URDF 文件通常包含在其中。

### 方法 3：使用在线资源

一些开源机器人项目可能提供 SO-100 的 URDF 文件，但需要验证其准确性。

## 配置步骤

1. **获取 URDF 文件后**，将其放置在项目目录中，例如：
   ```
   lerobot_upstream_ws/HIL-serl2/assets/so100.urdf
   ```

2. **更新配置文件** `train_config_hilserl.json`：
   ```json
   {
     "processor": {
       "inverse_kinematics": {
         "urdf_path": "lerobot_upstream_ws/HIL-serl2/assets/so100.urdf",
         "target_frame_name": "gripper_frame_link",
         ...
       }
     }
   }
   ```

3. **确认末端执行器框架名称**：
   - 默认值：`"gripper_frame_link"`
   - 如果 URDF 中使用不同的名称，需要修改 `target_frame_name`
   - 查看 URDF 文件中的 `<link name="...">` 标签，找到末端执行器链接

## 验证配置

配置完成后，启动 Actor 时应该看到：
- `[INFO] Initializing RobotKinematics with URDF: ...`
- 没有 `[ZELANDO_MOD] urdf_path is None/null` 的警告

## 注意事项

1. **URDF 文件路径**：可以使用绝对路径或相对路径（相对于配置文件所在目录）

2. **末端执行器框架名称**：如果 IK 解算失败，可能是框架名称不正确，需要检查 URDF 文件

3. **IK 稳定性**：LeRobot 使用 `placo` 库进行 IK 解算，在奇异点附近可能不稳定。如果遇到机械臂抖动，考虑：
   - 调整 `end_effector_bounds` 限制工作空间
   - 减小 `end_effector_step_sizes` 降低步长
   - 检查机械臂是否接近奇异姿态

4. **无 URDF 时的降级方案**：
   - 如果暂时没有 URDF 文件，系统会尝试将策略输出直接作为关节位置（假设策略输出的是关节位置增量）
   - **警告**：这要求策略被训练为输出关节位置，而不是笛卡尔增量
   - 对于 HIL-serl2 标准配置，这**不会正常工作**，因为策略输出的是笛卡尔增量

## 故障排除

### 问题 1：找不到 URDF 文件
- **错误**：`FileNotFoundError: [Errno 2] No such file or directory: '...'`
- **解决**：检查路径是否正确，使用绝对路径

### 问题 2：IK 解算失败
- **错误**：机械臂不动或动作异常
- **解决**：
  1. 检查 `target_frame_name` 是否正确
  2. 检查当前关节位置是否在合理范围内
  3. 检查目标位姿是否在 `end_effector_bounds` 内

### 问题 3：placo 库未安装
- **错误**：`ModuleNotFoundError: No module named 'placo'`
- **解决**：`pip install placo`

## 相关文件

- 配置文件：`lerobot_upstream_ws/HIL-serl2/configs/train_config_hilserl.json`
- IK 处理代码：`lerobot_upstream_ws/venv_gpu/lib/python3.12/site-packages/lerobot/robots/so100_follower/robot_kinematic_processor.py`
- 运动学类：`lerobot_upstream_ws/venv_gpu/lib/python3.12/site-packages/lerobot/model/kinematics.py`
