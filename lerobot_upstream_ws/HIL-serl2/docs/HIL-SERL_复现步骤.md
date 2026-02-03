# HIL-SERL 复现步骤（按文档完整流程）

本文档按 [LeRobot HIL-SERL 官方教程](https://github.com/huggingface/lerobot/blob/main/docs/source/hilserl.mdx) 及本目录**教程与副本**中的说明，在 `lerobot_upstream_ws/HIL-serl2` 下复现人在回路的样本高效强化学习（HIL-SERL）。**能用 lerobot 环境里的代码就不自己写**，全部基于 `gym_manipulator`、`lerobot-train`、`learner`/`actor` 模块。

**教程对照**（`HIL-serl2/教程与副本/`）：

| 文档 | 内容 |
|------|------|
| **流程介绍** | HIL-SERL 与普通 LeRobot 的区别；四步流程（配置→正负样本→演示→奖励模型→在线训练）；手柄 Success/Failure/Intervention 映射；避坑（eval bug、num_workers）。 |
| **遥操作与人类干预** | SO101 主从臂：L 键/被动触发、三阶段（自由探索→同步→遥操作）、S/ESC 回合结算；双轨制（控制走关节、训练走笛卡尔）、夹爪区间映射。 |
| **hil-serl教程** | 配置结构（GymManipulatorConfig、Processor Pipeline）、工作空间边界（lerobot-find-joint-limits）、采集与 ROI 裁剪、奖励分类器、Actor-Learner 启动、人类干预建议与超参。 |
| **ik解算** | IK 链路（MapTensor→EEReferenceAndDelta→EEBounds→Gripper→InverseKinematicsRLStep）；SO101 的 position_weight/orientation_weight；遥操作时 TeleopJointOverride 绕过 IK。 |

---

## 路径说明

- **复现目录**：`/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2`（若你习惯用 `HIL-serl2`，可自行建目录并复制本目录下 `configs/` 与 `scripts/` 使用）。
- **虚拟环境**：`lerobot_upstream_ws/venv_gpu`，所有命令均在该环境下执行。

---

## 第一步：环境与配置准备

**不要从零写配置**，LeRobot 已在 `HIL-serl2/configs/` 下提供三个关键文件（可参考 GitHub 的 lerobot-example-config-files）：

| 文件 | 作用 |
|------|------|
| `env_config.json` | 环境、SO-100 机器人、相机、**手柄 (gamepad)** 映射 |
| `reward_classifier.json` | 奖励模型（Reward Classifier）训练参数 |
| `policy_train.json` | HIL-SERL (SAC) 策略训练参数（含 env、dataset、reward_classifier 路径） |

### 1.1 修改 `env_config.json` 适配 SO-100 / SO-101

- **手柄 (Gamepad)**：`env.robot.type` 为 `so100_follower`，`env.teleop.type` 为 `gamepad`，`env.processor.control_mode` 为 `gamepad`。  
  手柄按键与 HIL-SERL 功能对应（见官方图）：**Success Button**（成功/奖励=1）、**Failure Button**（失败/奖励=0）、**Intervention Button**（人类接管）。键盘可替代：**s**=成功、**ESC**=失败、**Space**=干预（见 hil-serl 教程）。
- **SO-101 主从臂 (Leader)**：使用 `env_config_record.json` 或复制后改：`env.teleop.type` 为 `so101_leader`，`env.processor.control_mode` 为 `leader`；干预与回合结算见**遥操作与人类干预**：**L 键**进入/退出遥操作，**S**=成功、**ESC**=失败（键盘）。需配置 `env.processor.inverse_kinematics`（urdf_path、position_weight、orientation_weight、主从映射），见 **ik解算** 与 `docs/SO101_IK适配说明.md`。

请根据实际设备修改：

- `env.robot.port`、`env.robot.cameras` 的 `index_or_path`（如 `/dev/ttyACM0`、`/dev/video0`、`/dev/video2`）。
- 若有 URDF，在 `env.processor.inverse_kinematics.urdf_path` 和 `target_frame_name` 中填写；SO-101 建议设置 `position_weight: 1.0`、`orientation_weight: 0.01`（见 **ik解算**）。否则可先保持 `null`（部分流程仍可跑）。

**可选：工作空间边界**（见 hil-serl 教程）：运行 `lerobot-find-joint-limits`（或 `HIL-serl2/scripts/find_joint_limits.sh`），将输出的 min/max 末端位置填入 `end_effector_bounds`。

### 1.2 占位符替换

在三个配置中把 `<your_hf_id>` 换成你的 HuggingFace 用户名（或本地数据集路径对应的 repo_id）：

- `env_config.json`：`dataset.repo_id`（如 `username/so100_reward_data`、`username/so100_demos`）。
- `reward_classifier.json`：`dataset.repo_id`（与奖励数据一致，如 `username/so100_reward_data`）。
- `policy_train.json`：`dataset.repo_id`（与演示数据一致，如 `username/so100_demos`）；`env.processor.reward_classifier.pretrained_path` 指向**训练好的奖励模型**目录（如 `outputs/reward_classifier/checkpoints/last`）。

---

## 第二步：数据采集 (Data Collection)

**注意**：HIL-SERL 需要两类数据，**按顺序**采集。**不要用** `lerobot-record`，统一用 `gym_manipulator`。

### 2.1 采集“正负样本”（用于训练奖励模型）

目的：教机器人什么是“好”（成功）、什么是“坏”（失败）。

1. 在 `env_config.json` 中设置：
   - `mode`: `"record"`
   - `dataset.repo_id`: `<your_hf_id>/so100_reward_data`
   - `dataset.num_episodes_to_record`: 建议 **50–100**
   - `env.processor.reset.terminate_on_success`: **false**（便于多收一些成功帧）

2. **奖励数据采集时**建议将 `env.processor.reset.terminate_on_success` 设为 **false**，以便收集更多成功帧（见 hil-serl 教程）。

3. 运行采集（命令行可覆盖部分字段）：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config.json \
  --mode record \
  --dataset.repo_id "<your_hf_id>/so100_reward_data" \
  --dataset.num_episodes_to_record 100
```

4. 操作：用手柄控制机器人，**成功时按 Success 键**，**失败时按 Failure 键**（键盘则 **s** / **ESC**）。建议正负比例约 **1:1**。

也可使用脚本（需先在脚本内或 `env_config.json` 中写好 `repo_id`）：

```bash
./HIL-serl2/scripts/record_reward_data.sh
```

### 2.2 采集“成功演示”（用于策略初始化 Demo Buffer）

目的：给策略一个初始模仿对象（约 20–30 条高质量成功轨迹）。

1. 在 `env_config.json` 中设置：
   - `dataset.repo_id`: `<your_hf_id>/so100_demos`
   - `dataset.num_episodes_to_record`: **20**（或 30）
   - `env.processor.reset.terminate_on_success`: 可设为 **true**（仅成功结束的回合）

2. 再次运行采集：

```bash
python -m lerobot.rl.gym_manipulator \
  --config_path HIL-serl2/configs/env_config.json \
  --mode record \
  --dataset.repo_id "<your_hf_id>/so100_demos" \
  --dataset.num_episodes_to_record 20
```

或使用脚本：

```bash
./HIL-serl2/scripts/record_demos.sh
```

**可选：图像 ROI 裁剪**（见 hil-serl 教程）：采集完成后可用 `python -m lerobot.rl.crop_dataset_roi --repo-id <your_hf_id>/so100_demos` 交互选定裁剪区域，将输出的 `crop_params_dict` 写入配置的 `env.processor.image_preprocessing.crop_params_dict`。

---

## 第三步：训练奖励模型 (Reward Classifier)

在开始 RL 前，必须先有“裁判”（奖励模型）。

1. 确保 `reward_classifier.json` 中 `dataset.repo_id` 为**上一步 2.1** 采集的数据集（如 `username/so100_reward_data`）。

2. 训练：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

lerobot-train --config_path HIL-serl2/configs/reward_classifier.json
```

或：

```bash
./HIL-serl2/scripts/train_reward_classifier.sh
```

3. 验证：训练结束后查看 Loss 是否下降、准确率是否 >90%。模型默认会保存在 `outputs/` 下（由 `output_dir` 或默认路径决定），将 **checkpoints/last** 路径填回 `policy_train.json` 的 `env.processor.reward_classifier.pretrained_path`。

---

## 第四步：HIL-SERL 策略训练 (Online Training)

人在回路阶段：Learner 用 Demo + 在线数据更新 SAC，Actor 在真机上跑策略并支持人类干预。

### 4.1 配置

- `policy_train.json` 中：
  - `dataset.repo_id`：**2.2** 的演示数据集（如 `username/so100_demos`）。
  - `env.processor.reward_classifier.pretrained_path`：**第三步** 训练好的奖励模型目录（如 `outputs/reward_classifier/checkpoints/last`）。
  - `policy.pretrained_path`：可为 `null`（从 Demo Buffer 冷启动）。
- **使用 SO-101 主从臂在线训练时**：将 `policy_train.json` 的 `env` 与 `env_config_record.json` 对齐（`control_mode: "leader"`、`teleop.type: "so101_leader"`、`inverse_kinematics` 含 `urdf_path`、`position_weight`、`orientation_weight`、主从 scale/offset），干预与回合结算见 **遥操作与人类干预**（L 键、S/ESC）。

### 4.2 启动顺序

**终端 1 – Learner**

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python -m lerobot.rl.learner --config_path HIL-serl2/configs/policy_train.json
```

或：

```bash
./HIL-serl2/scripts/start_learner_policy_train.sh
```

**终端 2 – Actor**

```bash
python -m lerobot.rl.actor --config_path HIL-serl2/configs/policy_train.json
```

或：

```bash
./HIL-serl2/scripts/start_actor_policy_train.sh
```

### 4.3 人类干预

- **手柄**：按 **Intervention Button**（或键盘 **Space**）接管，纠正后松开交还控制。
- **SO-101 主从臂**：按键盘 **L** 进入遥操作（先同步再接管），再按 **L** 交还控制；详见 `docs/SO101_人工干预与遥操作流程.md` 与教程**遥操作与人类干预**（三阶段：自由探索→同步→遥操作）。
- 约 30–60 分钟后，所需干预次数应逐渐减少（见教程「人类干预指南」：干预率应逐渐下降）。
- 可在 WandB 中监控干预率与成功率（若在 `policy_train.json` 中开启 `wandb.enable`）。

---

## 避坑指南

1. **评估脚本**：根据 Issue #2051，`eval_policy.py` 在评估 HIL-SERL 时可能存在 bug，导致离线评估分数偏低。建议**以训练过程中的成功率和干预率为主**，不要过度依赖离线评估脚本。
2. **数据加载慢**：若出现约 1 it/s，检查是否启用多线程（如 `num_workers > 0`）及 `dataset.root` 是否指向本地数据。
3. **不要乱改核心**：RL 部分封装较深（Actor/Learner 异步通信），报错时优先检查 JSON 中的路径、`repo_id`、`pretrained_path` 是否指错。
4. **参数名**：采集时使用 `--dataset.num_episodes_to_record`，不要用 `--dataset.num_episodes`（与代码字段一致）。
5. **超参**（见 hil-serl 教程）：`temperature_init` 不宜过大（如 1e-2），否则干预效果变差；`policy_parameters_push_frequency` 可设为 1–2 s 以更快同步权重；`storage_device` 可设为 `"cuda"` 以减轻 CPU↔GPU 传输。

---

## 配置文件与脚本一览

- `HIL-serl2/configs/env_config.json`：SO-100 + gamepad 环境与采集（手柄 Success/Failure/Intervention）。
- `HIL-serl2/configs/env_config_record.json`：SO-101 + Leader 臂录制（control_mode: leader，含 IK 与主从映射；干预 L 键，S/ESC 回合结算）。
- `HIL-serl2/configs/reward_classifier.json`：奖励模型训练。
- `HIL-serl2/configs/policy_train.json`：HIL-SERL 策略训练（Learner + Actor）；若用 SO-101 主从臂，需将 `env` 改为与 `env_config_record.json` 一致（control_mode、teleop、inverse_kinematics 含 urdf_path、position_weight、orientation_weight）。
- `HIL-serl2/scripts/record_reward_data.sh`：采集奖励正负样本。
- `HIL-serl2/scripts/record_demos.sh`：采集成功演示。
- `HIL-serl2/scripts/train_reward_classifier.sh`：训练奖励模型。
- `HIL-serl2/scripts/start_learner_policy_train.sh` / `start_actor_policy_train.sh`：使用 `policy_train.json` 启动 Learner / Actor。

以上流程均使用 LeRobot 自带模块，未另写核心逻辑，仅通过配置与脚本串联完整复现路径。

**说明**：`reward_classifier.json` 必须通过 `lerobot-train` 启动（会加载 reward_classifier 策略类型）；`policy_train.json` 必须通过 `python -m lerobot.rl.learner` / `python -m lerobot.rl.actor` 启动（会加载 so100_follower、gamepad 等环境与策略）。直接在其他脚本里 `from_pretrained` 解析 JSON 而未导入对应机器人/策略模块时，可能报 `KeyError`，属正常现象。
