# HIL-SERL 复现步骤（按文档完整流程）

本文档按 [LeRobot HIL-SERL 官方教程](https://github.com/huggingface/lerobot/blob/main/docs/source/hilserl.mdx) 在 `lerobot_upstream_ws/HIL-SERL` 下复现人在回路的样本高效强化学习（HIL-SERL）。**能用 lerobot 环境里的代码就不自己写**，全部基于 `gym_manipulator`、`lerobot-train`、`learner`/`actor` 模块。

---

## 路径说明

- **复现目录**：`/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL`（若你习惯用 `HIL-serl2`，可自行建目录并复制本目录下 `configs/` 与 `scripts/` 使用）。
- **虚拟环境**：`lerobot_upstream_ws/venv_gpu`，所有命令均在该环境下执行。

---

## 第一步：环境与配置准备

**不要从零写配置**，LeRobot 已在 `HIL-SERL/configs/` 下提供三个关键文件（可参考 GitHub 的 lerobot-example-config-files）：

| 文件 | 作用 |
|------|------|
| `env_config.json` | 环境、SO-100 机器人、相机、**手柄 (gamepad)** 映射 |
| `reward_classifier.json` | 奖励模型（Reward Classifier）训练参数 |
| `policy_train.json` | HIL-SERL (SAC) 策略训练参数（含 env、dataset、reward_classifier 路径） |

### 1.1 修改 `env_config.json` 适配 SO-100

- `env.robot.type`：`so100_follower`（已配置）。
- `env.teleop.type`：`gamepad`（手柄）。
- `env.processor.control_mode`：`gamepad`。

手柄按键与 HIL-SERL 功能对应（见官方图）：

- **Success Button**：标记当前为成功（奖励=1）。
- **Failure Button**：标记当前为失败（奖励=0）。
- **Intervention Button**：人类接管（用于在线策略训练时干预）。

请根据实际设备修改：

- `env.robot.port`、`env.robot.cameras` 的 `index_or_path`（如 `/dev/ttyACM0`、`/dev/video0`、`/dev/video2`）。
- 若有 URDF，在 `env.processor.inverse_kinematics.urdf_path` 和 `target_frame_name` 中填写；否则可先保持 `null`（部分流程仍可跑）。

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

2. 运行采集（命令行可覆盖部分字段）：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python -m lerobot.rl.gym_manipulator \
  --config_path HIL-SERL/configs/env_config.json \
  --mode record \
  --dataset.repo_id "<your_hf_id>/so100_reward_data" \
  --dataset.num_episodes_to_record 100
```

3. 操作：用手柄控制机器人，**成功时按 Success 键**，**失败时按 Failure 键**。建议正负比例约 **1:1**。

也可使用脚本（需先在脚本内或 `env_config.json` 中写好 `repo_id`）：

```bash
./HIL-SERL/scripts/record_reward_data.sh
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
  --config_path HIL-SERL/configs/env_config.json \
  --mode record \
  --dataset.repo_id "<your_hf_id>/so100_demos" \
  --dataset.num_episodes_to_record 20
```

或使用脚本：

```bash
./HIL-SERL/scripts/record_demos.sh
```

---

## 第三步：训练奖励模型 (Reward Classifier)

在开始 RL 前，必须先有“裁判”（奖励模型）。

1. 确保 `reward_classifier.json` 中 `dataset.repo_id` 为**上一步 2.1** 采集的数据集（如 `username/so100_reward_data`）。

2. 训练：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

lerobot-train --config_path HIL-SERL/configs/reward_classifier.json
```

或：

```bash
./HIL-SERL/scripts/train_reward_classifier.sh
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

### 4.2 启动顺序

**终端 1 – Learner**

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python -m lerobot.rl.learner --config_path HIL-SERL/configs/policy_train.json
```

或：

```bash
./HIL-SERL/scripts/start_learner_policy_train.sh
```

**终端 2 – Actor**

```bash
python -m lerobot.rl.actor --config_path HIL-SERL/configs/policy_train.json
```

或：

```bash
./HIL-SERL/scripts/start_actor_policy_train.sh
```

### 4.3 人类干预

- 机器人自主运行时，若即将撞墙或卡住，按手柄 **Intervention Button**（或键盘 **Space**）接管，纠正后松开交还控制。
- 约 30–60 分钟后，所需干预次数应逐渐减少。
- 可在 WandB 中监控干预率与成功率（若在 `policy_train.json` 中开启 `wandb.enable`）。

---

## 避坑指南

1. **评估脚本**：根据 Issue #2051，`eval_policy.py` 在评估 HIL-SERL 时可能存在 bug，导致离线评估分数偏低。建议**以训练过程中的成功率和干预率为主**，不要过度依赖离线评估脚本。
2. **数据加载慢**：若出现约 1 it/s，检查是否启用多线程（如 `num_workers > 0`）及 `dataset.root` 是否指向本地数据。
3. **不要乱改核心**：RL 部分封装较深（Actor/Learner 异步通信），报错时优先检查 JSON 中的路径、`repo_id`、`pretrained_path` 是否指错。
4. **参数名**：采集时使用 `--dataset.num_episodes_to_record`，不要用 `--dataset.num_episodes`（与代码字段一致）。

---

## 配置文件与脚本一览

- `HIL-SERL/configs/env_config.json`：SO-100 + gamepad 环境与采集。
- `HIL-SERL/configs/reward_classifier.json`：奖励模型训练。
- `HIL-SERL/configs/policy_train.json`：HIL-SERL 策略训练（Learner + Actor）。
- `HIL-SERL/scripts/record_reward_data.sh`：采集奖励正负样本。
- `HIL-SERL/scripts/record_demos.sh`：采集成功演示。
- `HIL-SERL/scripts/train_reward_classifier.sh`：训练奖励模型。
- `HIL-SERL/scripts/start_learner_policy_train.sh` / `start_actor_policy_train.sh`：使用 `policy_train.json` 启动 Learner / Actor。

以上流程均使用 LeRobot 自带模块，未另写核心逻辑，仅通过配置与脚本串联完整复现路径。

**说明**：`reward_classifier.json` 必须通过 `lerobot-train` 启动（会加载 reward_classifier 策略类型）；`policy_train.json` 必须通过 `python -m lerobot.rl.learner` / `python -m lerobot.rl.actor` 启动（会加载 so100_follower、gamepad 等环境与策略）。直接在其他脚本里 `from_pretrained` 解析 JSON 而未导入对应机器人/策略模块时，可能报 `KeyError`，属正常现象。
