# HIL-SERL 基础设施说明（HIL-serl2）

**本目录** `/home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2` 为 HIL-SERL 的**唯一工作路径**：配置、脚本、文档及对 lerobot 的修改均在此进行，**不直接改 venv 里的 lerobot 原件**；后续改动只改本文件夹下的文件。

---

## 原件与副本

- **原本（原件）**：未修改的 lerobot 源码在 **`HIL-serl2/教程与副本/lerobot-main`**（即 `lerobot-main` 附件）。venv 中的 lerobot 应尽量保持与「原本」一致，不做长期改动。
- **副本（改动）**：HIL-SERL/SO101 相关改动放在 **`HIL-serl2/lerobot_patches/`**，按需同步到 venv。
- **恢复原件**：若希望 venv 中的 lerobot 恢复为未修改状态，在 `lerobot_upstream_ws` 下执行：
  ```bash
  ./HIL-serl2/restore_lerobot_from_original.sh
  ```
  会从 `教程与副本/lerobot-main/src/lerobot` 恢复 `envs/configs.py`、`processor/hil_processor.py`、`rl/gym_manipulator.py`。`robots/so100_follower/` 在原本中为 `so_follower`，路径不一致，不自动覆盖。
- **应用副本**：需要 HIL-SERL 改动生效时，在 `lerobot_upstream_ws` 下执行：
  ```bash
  ./HIL-serl2/apply_patches.sh
  ```
  会将 `lerobot_patches/` 覆盖到 venv 的 lerobot。

---

## 目录结构

```
HIL-serl2/
├── configs/           # 所有 HIL-SERL 相关配置（env、reward_classifier、policy_train、train_config_hilserl 等）
├── docs/              # 复现步骤、SO101 IK/人工干预与遥操作说明等
├── scripts/           # 启动 Learner/Actor、采集、预训练、合并数据集等脚本
├── 教程与副本/        # 教程与原本 lerobot 附件
│   └── lerobot-main/ # 原本（原件）lerobot 源码，用于 restore
├── lerobot_patches/   # 对 lerobot 的改动（副本），在此编辑后通过 apply_patches.sh 同步到 venv
├── outputs/           # 本目录下运行产生的日志等（训练 checkpoint 仍在 lerobot_upstream_ws/outputs/train/）
├── INFRA.md           # 本说明
├── restore_lerobot_from_original.sh  # 从原本恢复 venv 中的 lerobot（不保留改动）
├── apply_patches.sh   # 将 lerobot_patches 同步到 venv_gpu 中的 lerobot
└── README.md          # 使用与复现入口
```

---

## 路径约定

- **工作根目录**：所有脚本在 `lerobot_upstream_ws` 下执行（`cd lerobot_upstream_ws`），配置与脚本路径使用 **HIL-serl2/** 相对该根目录（例如 `HIL-serl2/configs/train_config_hilserl.json`）。
- **模型与在线数据**：训练输出仍在 `lerobot_upstream_ws/outputs/train/<job>/`；config 内 `output_dir`、`dataset.repo_id`、`urdf_path` 等保持与现有约定一致。URDF 使用 `lerobot_upstream_ws/assets/so101_official/so101_new_calib.urdf`（assets 在 workspace 根目录，不放在 HIL-serl2 内）。

---

## lerobot 修改（lerobot_patches，副本）

对 LeRobot 的 HIL-SERL/SO101 适配放在 **HIL-serl2/lerobot_patches/**（副本），与 venv 中包内路径一致：

- `envs/configs.py` — InverseKinematicsConfig 增加 position_weight / orientation_weight
- `processor/hil_processor.py` — Sync 阶段、L 键、退出遥操作时重置 _sync_phase_done 等
- `robots/so100_follower/robot_kinematic_processor.py` — InverseKinematicsRLStep 使用 IK 权重
- `rl/gym_manipulator.py` — 构建 IK 步时传入权重

**修改流程**：只改 **HIL-serl2/lerobot_patches/** 下文件，不改 venv 原件；改完后执行：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./HIL-serl2/apply_patches.sh
```

脚本会将 `lerobot_patches/` 覆盖到 `venv_gpu/lib/python3.12/site-packages/lerobot/`。若需恢复 venv 为原本状态，执行 `./HIL-serl2/restore_lerobot_from_original.sh`（参考「原件与副本」一节）。

---

## 使用入口

- **复现与配置**：见 [README.md](README.md)、[docs/HIL-SERL_复现步骤.md](docs/HIL-SERL_复现步骤.md)。
- **SO101 IK / 遥操作**：见 [docs/SO101_IK适配说明.md](docs/SO101_IK适配说明.md)、[docs/SO101_人工干预与遥操作流程.md](docs/SO101_人工干预与遥操作流程.md)。
- **启动训练**：在 `lerobot_upstream_ws` 下执行 `./HIL-serl2/scripts/start_learner.sh`、`./HIL-serl2/scripts/start_actor.sh`（或对应 policy_train / 预训练脚本）。
