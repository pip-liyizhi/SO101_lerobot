# HIL-SERL 在 SO-101 上的 IK（逆运动学）适配说明

本文档说明 HIL-SERL 在 SO-101 机械臂上的逆运动学（IK）计算流程与配置方式。IK 基于 **placo** 库的优化方法（Optimization-based），使用官方新校准 URDF：`so101_new_calib.urdf`。与 `HIL-serl2/教程与副本/ik解算` 中的链路与权重一致，并补充配置与代码位置。

---

## 1. 核心逻辑概览

- **输入**：策略网络输出的末端笛卡尔空间增量 \((\Delta x, \Delta y, \Delta z, \Delta rx, \Delta ry, \Delta rz)\) + 夹爪动作。
- **核心转换**：当前末端位姿 (FK) + 增量 → 目标末端位姿 → IK Solver (placo) → 目标关节角度。
- **工具库**：placo（C++ 机器人运动学优化库）。
- **模型文件**：`so101_new_calib.urdf`（官方新校准版），末端连杆：`gripper_frame_link`。

---

## 2. Action Pipeline 计算步骤

流程在 `gym_manipulator.py` 的 Action Pipeline 中按顺序执行：

| 步骤 | 处理器 | 作用 |
|------|--------|------|
| 1 | **MapTensorToDeltaActionDictStep** | 将策略输出的 Tensor 拆成字典：`delta_x/y/z`、`gripper` 等。 |
| 2 | **MapDeltaActionToRobotActionStep** | 将增量动作转为机器人动作格式。 |
| 3 | **EEReferenceAndDelta** | FK 得到当前末端位姿，叠加增量得到目标位姿 \(P_{target}, R_{target}\)。 |
| 4 | **EEBoundsAndSafety** | 将 \(P_{target}\) 限制在 `end_effector_bounds` 内，并限制单步最大位移（如 3 cm）。 |
| 5 | **GripperVelocityToJoint** | 夹爪不参与 IK，根据策略 0/1 映射为开/关目标角度（可配 `gripper_open_range` / `gripper_close_range`）。 |
| 6 | **InverseKinematicsRLStep** | 调用 placo IK：初始猜测为当前关节角，目标为 Step 3 的末端位姿；使用 **position_weight**、**orientation_weight**。 |
| 7 | **RobotActionToPolicyActionProcessorStep** | 将关节空间动作转为策略输出格式。 |
| 8 | **TeleopJointOverrideStep** | 遥操作时用主臂映射关节覆盖 IK 输出。 |

---

## 3. SO-101 的 IK 权重配置

SO-101 为 5/6 自由度臂，无法在所有位形下同时满足 6D 位姿。通过降低姿态权重、提高位置权重，可优先保证末端 **位置 (XYZ)** 到达，**姿态 (旋转)** 为软约束，从而提高 IK 求解成功率和稳定性。

在配置中已增加并默认使用：

- **position_weight**: `1.0`（位置约束权重大，必须尽量到达）
- **orientation_weight**: `0.01`（姿态约束权重小，“差不多即可”）

配置位置：`env.processor.inverse_kinematics` 下：

```json
"inverse_kinematics": {
  "urdf_path": "/home/leaprobotics002/project/lerobot_upstream_ws/assets/so101_official/so101_new_calib.urdf",
  "target_frame_name": "gripper_frame_link",
  "end_effector_bounds": { "min": [0.16, -0.08, 0.0], "max": [0.24, 0.2, 0.12] },
  "end_effector_step_sizes": { "x": 0.02, "y": 0.02, "z": 0.02 },
  "position_weight": 1.0,
  "orientation_weight": 0.01,
  "leader_to_follower_scale": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
  "leader_to_follower_offset": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
}
```

代码对应关系：

- **InverseKinematicsConfig**（`lerobot/envs/configs.py`）：增加 `position_weight`、`orientation_weight` 字段，默认 1.0 / 0.01。
- **InverseKinematicsRLStep**（`lerobot/robots/so100_follower/robot_kinematic_processor.py`）：构造时接收上述权重，调用 `RobotKinematics.inverse_kinematics(..., position_weight=..., orientation_weight=...)`。
- **RobotKinematics**（`lerobot/model/kinematics.py`）：`inverse_kinematics()` 将权重传给 placo 的 frame task：`tip_frame.configure(..., position_weight, orientation_weight)`。

---

## 4. 遥操作模式（IS_INTERVENTION=True）

在 **遥操作模式** 下，不经过上述 IK 流程：

- **TeleopJointOverrideStep** 直接读取主臂 (Leader) 的关节角度。
- 经线性映射 \(q_{follower} = q_{leader} \times scale + offset\)（`leader_to_follower_scale` / `leader_to_follower_offset`）覆盖 IK 输出。
- 这样主从结构相似时更顺滑，并避免 IK 奇异点导致的抖动。

---

## 5. 已修改文件与配置

| 类型 | 路径 | 修改内容 |
|------|------|----------|
| 配置类 | `lerobot/envs/configs.py` | `InverseKinematicsConfig` 增加 `position_weight`、`orientation_weight`。 |
| IK 步 | `lerobot/robots/so100_follower/robot_kinematic_processor.py` | `InverseKinematicsRLStep` 增加权重参数并传入 `kinematics.inverse_kinematics()`。 |
| 构建管线 | `lerobot/rl/gym_manipulator.py` | 构建 `InverseKinematicsRLStep` 时从 `cfg.processor.inverse_kinematics` 传入权重。 |
| SO101 录制 | `HIL-serl2/configs/env_config_record.json` | 填写 `urdf_path`、`target_frame_name`、`position_weight`、`orientation_weight`、主从映射。 |
| SO101 训练 | `HIL-serl2/configs/train_config_hilserl.json` | 同上；`urdf_path` 使用 `lerobot_upstream_ws/assets/so101_official/so101_new_calib.urdf`。 |

确保本机存在 `assets/so101_official/so101_new_calib.urdf`（或修改为实际路径）。以上即完成 HIL-SERL 到 SO-101 的 IK 适应性改动。
