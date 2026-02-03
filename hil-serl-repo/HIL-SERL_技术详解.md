# HIL-SERL 技术详解

基于官方仓库 https://github.com/rail-berkeley/hil-serl 的代码与文档整理。

---

## 一、项目概述

**HIL-SERL**（Human-in-the-Loop Sample-Efficient Robotic Reinforcement Learning）是 UC Berkeley RAIL 实验室提出的**人机协同强化学习**系统，用于训练**精确、灵巧的机器人操作策略**。核心思想是：用少量人类遥操作示范 + 在线训练时的人类干预 + 奖励分类器提供的稀疏奖励，在真实机器人上高效学习到接近 100% 成功率的策略。

- **论文**：*Precise and Dexterous Robotic Manipulation via Human-in-the-Loop Reinforcement Learning* (Luo et al., 2024)
- **技术栈**：JAX/Flax、Gymnasium、agentlace（分布式 actor-learner 通信）

---

## 二、整体架构

### 2.1 系统架构图（概念）

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         HIL-SERL 训练架构                                 │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   [Actor 节点]                    网络 (agentlace)              [Learner 节点]  │
│   - 在真实/仿真环境中 rollout      ←── 发送 transition ───       - 从 buffer 采样  │
│   - 用当前策略采样动作             ─── 下发最新参数 ───→          - SAC 更新策略   │
│   - 支持 Spacemouse 干预          ←── 同步 stats ───             - 保存 checkpoint │
│   - 数据写入 DataStore (queue)                                       │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

- **Actor**：负责与环境交互、收集 `(s, a, s', r, mask)`，通过 **agentlace** 的 `TrainerClient` 把数据推到 Learner 的 **DataStore**，并接收 Learner 下发的网络参数。
- **Learner**：运行 **TrainerServer**，从 **Replay Buffer** 和 **Demo Buffer** 采样，按 **RLPD** 方式（一半在线、一半 demo）更新 **SAC** 策略，并周期性把参数 publish 给 Actor。

两者**异步、分布式**运行，可分别跑在不同机器上（例如 Actor 连机器人，Learner 在 GPU 服务器）。

### 2.2 代码目录与职责

| 目录/模块 | 职责 |
|-----------|------|
| **examples/** | 入口脚本：`train_rlpd.py`（主 RL 训练）、`train_reward_classifier.py`、`train_bc.py`、`record_demos.py`、`record_success_fail.py` |
| **examples/experiments/** | 各任务配置与 env：如 `ram_insertion/config.py`、`wrapper.py`，以及 `run_actor.sh` / `run_learner.sh` |
| **serl_launcher/agents/** | 策略算法：SAC、SAC-Hybrid（单/双臂+学习夹爪）、BC |
| **serl_launcher/networks/** | 网络结构：Actor-Critic、Reward Classifier、MLP、Lagrange 乘子等 |
| **serl_launcher/data/** | Replay Buffer、DataStore（含 MemoryEfficientReplayBufferDataStore） |
| **serl_launcher/vision/** | 图像编码：ResNet、数据增强（random crop）等 |
| **serl_launcher/wrappers/** | 观测封装、chunking、归一化等 |
| **serl_robot_infra/** | 真实机器人接口：Franka 服务器、gym `franka_env` |

---

## 三、是否要预训练？

- **策略网络（SAC）**：**不强制预训练**。  
  - 默认从 **随机初始化** 开始在线 RL。  
  - 可选：用 `train_bc.py` 在 demo 上做 **BC 预训练**，得到更好的初始策略；代码里 RL 入口是 `train_rlpd.py`，不依赖 BC checkpoint。
- **图像编码器**：**使用预训练**。  
  - 默认 `encoder_type="resnet-pretrained"`：**ResNet-10** 在 **ImageNet-1K** 上预训练，权重从 `~/.serl/resnet10_params.pkl`（或官方 release）加载，**frozen**（`resnetv1-10-frozen`），只训练后面的 spatial pooling + MLP。
- **奖励分类器**：**必须单独训练**。  
  - 先用 `record_success_fail.py` 采集「成功 / 失败」图像对，再用 `train_reward_classifier.py` 训练二分类器，权重存到 `classifier_ckpt/`，供 env 的 `reward_func` 使用。  
  - 分类器同样用预训练 ResNet-10 做 backbone。

因此：**算法层面不要求对策略做预训练**，但**视觉编码器和奖励分类器都依赖预训练/离线训练**。

---

## 四、训练与推理流程

### 4.1 完整训练流水线（以 RAM Insertion 为例）

1. **配置环境**  
   - 在 `experiments/ram_insertion/config.py` 里改 `SERVER_URL`、相机、`TARGET_POSE`/`GRASP_POSE`/`RESET_POSE`、限位等。

2. **训练奖励分类器**  
   - `record_success_fail.py --exp_name ram_insertion --successes_needed 200`：遥操作过程中按住空格标记「成功」transition，其余为失败。  
   - `train_reward_classifier.py --exp_name ram_insertion`：正负样本二分类，保存到 `classifier_ckpt/`。

3. **采集示范**  
   - `record_demos.py --exp_name ram_insertion --successes_needed 20`：用 Spacemouse 完成 20 条成功轨迹，存到 `demo_data/`。

4. **启动 Actor 与 Learner**  
   - 在 `experiments/ram_insertion/` 下执行 `run_actor.sh` 和 `run_learner.sh`（需在脚本里填 `checkpoint_path`、`demo_path`）。  
   - Learner 启动时把 demo 加载进 **demo_buffer**，等 **replay_buffer** 达到 `training_starts` 条后再开始更新，并下发初始网络给 Actor。

5. **在线训练 + 人类干预**  
   - Actor 用当前策略与环境交互；人类可用 Spacemouse **干预**，干预时的动作会覆盖策略动作并写入 **intvn_data_store**，这些 transition 同时进入 **replay_buffer** 和 **demo_buffer**。  
   - Learner 每步从 replay 和 demo 各采样一半组成 batch（**RLPD**），更新 SAC；定期 publish 参数、写 checkpoint。

6. **评估**  
   - 在 `run_actor.sh` 中加 `--eval_checkpoint_step=STEP --eval_n_trajs=N`，只跑 Actor，加载指定 step 的 checkpoint 做 N 条轨迹评估。

### 4.2 推理流程

- 使用 **与训练相同的 env**（含 `MultiCameraBinaryRewardClassifierWrapper` 等），但推理时只关心动作输出，不依赖奖励分类器输出。  
- 加载 checkpoint：`checkpoints.restore_checkpoint(..., agent.state, step=eval_checkpoint_step)`，然后循环 `agent.sample_actions(obs, argmax=False, seed=key)` 与 `env.step(actions)`。  
- 对应代码在 `train_rlpd.py` 的 `actor()` 分支里 `if FLAGS.eval_checkpoint_step` 一段。

---

## 五、代码实现逻辑概要

### 5.1 入口与配置

- **主入口**：`examples/train_rlpd.py`。  
- 通过 `CONFIG_MAPPING[FLAGS.exp_name]()` 得到任务配置（如 `TrainConfig`），包含 `image_keys`、`classifier_keys`、`encoder_type`、`setup_mode`、`get_environment()` 等。  
- `config.get_environment(fake_env, save_video, classifier)` 构建 env：先任务特定 wrapper（如 `RAMEnv`），再 `GripperCloseEnv`、`SpacemouseIntervention`、`RelativeFrame`、`Quat2EulerWrapper`、`SERLObsWrapper`、`ChunkingWrapper`，若 `classifier=True` 再包一层 `MultiCameraBinaryRewardClassifierWrapper`，其 `reward_func` 内部调用 `classifier(obs)`（sigmoid > 0.85 等）给出 0/1 奖励。

### 5.2 Actor 逻辑（train_rlpd.py）

- 创建 `QueuedDataStore`（actor_env、actor_env_intvn），用 **TrainerClient** 连到 Learner，并注册 `recv_network_callback` 以更新本地策略参数。  
- 若 `eval_checkpoint_step > 0`：恢复该 step 的 checkpoint，跑 `eval_n_trajs` 条轨迹，统计成功率和耗时，然后退出。  
- 否则进入训练循环：  
  - 前 `random_steps` 步随机动作，之后用 `agent.sample_actions(obs)` 得到动作。  
  - `env.step(actions)`；若 `info` 中有 `intervene_action`，则用其覆盖 `actions`，并把该 transition 同时写入 `data_store` 和 `intvn_data_store`。  
  - 每条 transition 都写入主 `data_store`，供 Learner 拉取。  
  - 每隔 `buffer_period` 把内存中的 transitions 写入 `checkpoint_path/buffer/` 和 `checkpoint_path/demo_buffer/` 的 pkl，便于恢复。

### 5.3 Learner 逻辑（train_rlpd.py）

- 创建 **MemoryEfficientReplayBufferDataStore** 作为 replay 和 demo buffer，从 `demo_path` 的 pkl 加载 demo 到 demo_buffer；若存在已有 `checkpoint_path` 的 buffer/demo_buffer 目录，则加载以支持 resume。  
- 启动 **TrainerServer**，注册两个 data store：`actor_env`（replay）、`actor_env_intvn`（demo）；等 `len(replay_buffer) >= training_starts` 后，**publish_network** 发初始参数给 Actor。  
- 训练循环：  
  - 用 **50/50** 从 replay 和 demo 各取 `batch_size//2`，`concat_batches` 成一个大 batch（**RLPD**）。  
  - 先做若干次仅更新 **critic**（及 hybrid 时的 grasp_critic）的 step（`cta_ratio - 1` 次），再做一次同时更新 **critic + actor + temperature** 的 step。  
  - 每隔 `steps_per_update` 步 `server.publish_network(agent.state.params)`；每隔 `checkpoint_period` 步保存 checkpoint。

### 5.4 奖励分类器

- **数据**：`record_success_fail.py` 里，按住空格标为正样本，否则负样本；保存 `*success*.pkl` 与 `*failure*.pkl` 到 `classifier_data/`。  
- **训练**：`train_reward_classifier.py` 用 `create_classifier()` 建 BinaryClassifier（预训练 ResNet-10 + 自定义 head），对正负样本 50/50 采样，sigmoid BCE 损失，带 random crop 数据增强，训练若干 epoch 后保存到 `classifier_ckpt/`。  
- **使用**：env 的 `reward_func(obs)` 里用 `load_classifier_func(..., checkpoint_path="classifier_ckpt/")` 得到 jit 后的分类函数，对当前 obs 输出 logit，再 `sigmoid > 0.85`（并可加 z 位置等先验）得到 0/1 奖励。

---

## 六、强化学习逻辑与算法

### 6.1 算法：SAC + RLPD + 人类干预

- **SAC（Soft Actor-Critic）**：  
  - 策略为 **Tanh-squashed Gaussian**，带可学习 **temperature**（用 Lagrange 乘子满足目标熵约束）。  
  - **Critic**：多 ensemble（默认 2），target 用下一状态下一动作的 Q 取 min 再做 TD backup；可选 `backup_entropy` 在 target 里减 temperature * log_prob。  
  - **Actor**：最大化 `Q(s,a) - temperature * log π(a|s)`。  
  - 与标准 SAC 一致，无额外 off-policy 偏差修正。

- **RLPD（Reinforcement Learning with Prior Data）**：  
  - 同一 batch 中 **一半来自在线 replay buffer，一半来自 demo buffer**。  
  - 这样既利用人类示范分布，又用在线数据覆盖当前策略分布，加速且稳定。

- **人类在环**：  
  - 干预时用人类动作替代策略动作，该 transition 同时进 **replay** 和 **demo**，因此人类「纠正」的轨迹会像示范一样被 50/50 采样到，引导策略向正确行为靠拢。  
  - 文档建议：前期多干预、后期减少，并可用干预故意制造失败再让策略学习恢复。

### 6.2 奖励形式

- **稀疏**：仅由奖励分类器在「成功」时刻给 1，其余为 0；episode 内大部分 step 的 reward=0，依赖 value backup 传播。  
- 可选在 config 里设 `reward_bias`，在 SAC 的 `batch["rewards"]` 上整体加一个常数（代码里在 `update()` 里做）。

---

## 七、模型结构

### 7.1 观测与动作

- **观测**（由 `SERLObsWrapper` 等整理）：  
  - **图像**：多相机（如 `wrist_1`, `wrist_2`），每个 key 对应一张 crop 后的图像。  
  - **状态**：`state` 包含 `tcp_pose`、`tcp_vel`、`tcp_force`、`tcp_torque`、`gripper_pose` 等（由任务 `proprio_keys` 决定）。  
- **动作**：连续，维度由 env 定义（如 7 维：平移+旋转+夹爪），经过 **Tanh** 压到 [-1,1] 再按 `ACTION_SCALE` 映射到实际控制量。

### 7.2 策略网络（Actor）

- **编码器**：  
  - 每个 `image_key` 一个 **PreTrainedResNetEncoder**（ResNet-10 frozen + spatial learned embeddings，bottleneck 256），多视角特征 concat；  
  - **state** 经 Dense + LayerNorm + tanh 得到 proprio 嵌入（64 维），与图像特征 concat。  
- **MLP**：两层 256 维，tanh，输出 **mean** 和 **log_std**（或可学习 uniform std），再经 **TanhMultivariateNormalDiag** 得到动作分布，采样后即 Tanh 压过的动作。

### 7.3 价值网络（Critic）

- **编码器**：与 Actor **共享结构**（各自参数），同样 ResNet-10 + state 嵌入。  
- **Q 网络**：观测编码与动作 concat 后过 MLP（256×2），输出标量 Q；**ensemblize** 成 2 个 Q，训练时用 min Q 做 target，减少过估计。

### 7.4 奖励分类器

- **编码器**：与策略/价值相同的 **PreTrainedResNetEncoder** + 多视角 stack，**use_proprio=False**。  
- **Head**：Dense(256) → Dropout(0.1) → LayerNorm → ReLU → Dense(1)，输出 logit；训练时用 sigmoid BCE，推理时 sigmoid > 0.85 判为成功。

### 7.5 Hybrid 变体（学习夹爪）

- **setup_mode** 为 `single-arm-learned-gripper` 或 `dual-arm-learned-gripper` 时，使用 **SACAgentHybridSingleArm** / **SACAgentHybridDualArm**。  
- 除主 critic 外，增加 **GraspCritic**（只吃 obs，输出多维，如 3 维），用于 grasp 阶段的辅助约束；transition 里可有 `grasp_penalty`，与主 reward 一起参与训练。  
- 其余与标准 SAC 相同：Actor、temperature、主 Critic 结构类似，只是多了一个 grasp critic 的 loss 和更新。

---

## 八、核心代码文件一览

| 功能 | 文件 |
|------|------|
| 主训练入口（Actor/Learner） | `examples/train_rlpd.py` |
| SAC 算法与 create_pixels | `serl_launcher/agents/continuous/sac.py` |
| Actor-Critic / Policy 网络 | `serl_launcher/networks/actor_critic_nets.py` |
| 奖励分类器定义与加载 | `serl_launcher/networks/reward_classifier.py` |
| 奖励分类器训练 | `examples/train_reward_classifier.py` |
| 示范采集 | `examples/record_demos.py` |
| 成功/失败采集 | `examples/record_success_fail.py` |
| 构建 SAC agent（像素观测） | `serl_launcher/utils/launcher.py`（`make_sac_pixel_agent` 等） |
| 编码器（多图+state） | `serl_launcher/common/encoding.py` |
| ResNet 与预训练封装 | `serl_launcher/vision/resnet_v1.py` |
| 任务配置与 env 构建 | `examples/experiments/ram_insertion/config.py` 及各任务 `wrapper.py` |

---

## 九、小结

- **架构**：分布式 Actor-Learner，通过 agentlace 传数据和参数；训练前需单独训练奖励分类器并采集少量 demo。  
- **算法**：SAC + RLPD（50% 在线 50% demo）+ 人类 Spacemouse 干预；奖励为分类器给出的稀疏 0/1。  
- **预训练**：策略可不预训练；视觉编码器用 ImageNet 预训练 ResNet-10（frozen）；奖励分类器必须离线训练。  
- **模型**：多相机 ResNet-10（frozen）+ spatial pooling + state 嵌入 → MLP → Actor（Tanh Gaussian）/ Critic（ensemble Q）；分类器为同一 backbone + 小 head。  
- **流程**：配置 → 采集成功/失败 → 训练分类器 → 采集 demo → 启动 Actor+Learner → 在线训练（可随时干预）→ 评估时只跑 Actor 加载指定 checkpoint。

以上内容均对应仓库当前 main 分支的代码与 `README.md`、`docs/franka_walkthrough.md` 的说明。
