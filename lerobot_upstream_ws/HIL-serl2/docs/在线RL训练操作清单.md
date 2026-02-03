# 在线 RL 训练操作清单

前置训练（奖励模型 50 条）已完成，奖励模型路径已写入各配置。按下列顺序进行在线 RL 训练。

**注意**：若 `output_dir` 已存在且无 checkpoint（如首次启动），需保证 `resume: false`；若目录已存在且 `resume: false` 会报错，可删除该空目录或改用新的 `output_dir`（如 `outputs/train/hil_online_run2`）。

---

## 一、启动前检查

| 项 | 说明 |
|----|------|
| 奖励模型 | 已训练并写入配置：`outputs/reward_classifier_50ep/checkpoints/last/pretrained_model` |
| 机械臂 | 从臂接好（如 `/dev/ttyACM0`），主臂若用 Leader 模式需接好 |
| 摄像头 | 至少 front、side 两个（policy_train）；若用 train_config_hilserl 需 front、side、top 三个 |
| 手柄/键盘 | policy_train 为 gamepad；train_config_hilserl 为 leader（主臂） |
| 串口权限 | 脚本内会执行 `sudo chmod 666 /dev/ttyACM*`，必要时先执行一次 |

---

## 二、两种在线 RL 配置（二选一）

### 方式 A：policy_train.json（2 摄像头 + 手柄）

- **配置**：`HIL-serl2/configs/policy_train.json`
- **摄像头**：front、side（2 个）
- **控制**：gamepad（手柄）
- **输出**：`outputs/train/hil_online_policy_train`
- **离线 buffer**：当前 `dataset.repo_id` 为 `local/so100_reward_data_60ep_2`（50 条），可作冷启动；若有 `local/so100_demos` 可改为该 repo_id。

**启动：**

1. **终端 1 - 先启动 Learner（必须用本脚本，与 policy_train 配套）**
   ```bash
   cd /home/leaprobotics002/project/lerobot_upstream_ws
   ./HIL-serl2/scripts/start_learner_policy_train.sh
   ```
   **必须等到终端 1 出现 `[LEARNER] gRPC server started` 后再启动 Actor。** 若用 `start_learner.sh` 则用的是 train_config_hilserl.json，与 policy_train 不配套，Actor 会报 DEADLINE_EXCEEDED 连不上。

2. **终端 2 - 再启动 Actor**
   ```bash
   cd /home/leaprobotics002/project/lerobot_upstream_ws
   ./HIL-serl2/scripts/start_actor_policy_train.sh
   ```

---

### 方式 B：train_config_hilserl.json（3 摄像头 + 主臂 Leader）

- **配置**：`HIL-serl2/configs/train_config_hilserl.json`
- **摄像头**：front、side、top（3 个）
- **控制**：leader（主臂遥操作）
- **输出**：配置内 `output_dir`（当前为已有 run，且 `resume: true`）

**启动：**

1. **终端 1 - 先启动 Learner**
   ```bash
   cd /home/leaprobotics002/project/lerobot_upstream_ws
   ./HIL-serl2/scripts/start_learner.sh
   ```
   等待 Learner 就绪（如 gRPC server started）。

2. **终端 2 - 再启动 Actor**
   ```bash
   cd /home/leaprobotics002/project/lerobot_upstream_ws
   ./HIL-serl2/scripts/start_actor.sh
   ```

---

## 三、训练中操作（Actor 端）

| 操作 | 按键/动作 | 说明 |
|------|-----------|------|
| 切换遥操作/策略 | **L 键**（或主臂移动约 0.5°） | 遥操作时你控制，策略时机器人自由探索 |
| 本回合成功并保存 | **S 键** | 标记成功、结束本回合并写入 buffer |
| 本回合失败并结束 | **ESC** | 标记失败、结束本回合 |
| 退出程序 | **Ctrl+C** | 先停 Actor，再停 Learner |

- 每回合数据由 Actor 发到 Learner，Learner 写入 `output_dir/dataset` 并定期保存 checkpoint。
- Actor 会在回合结束后从 Learner 拉取最新策略权重。

**按 ESC/S 无反应时**：L/S/ESC 依赖“键盘监听”在**本终端**内读键。
1. 看启动时是否打印 `[键盘] L/S/ESC 监听已启动`；若打印 `未启动（stdin 非 TTY）`，请在本机**真实终端**里直接运行 Actor（不要用重定向、后台或 IDE 无 TTY 的运行方式）。
2. 按键时**务必让运行 Actor 的终端窗口获得焦点**（用鼠标点一下该窗口再按 L/S/ESC）。
3. 按键后若终端里出现 `[键盘] 已按 S` 或 `已按 ESC`，说明监听正常，本回合会在下一步被结束。

---

## 四、可选操作

| 需求 | 操作 |
|------|------|
| 清空此前在线数据重新收集 | 启动 Actor 前执行：`HIL_CLEAR_ONLINE_DATA=1 ./HIL-serl2/scripts/start_actor.sh`（方式 B）；policy_train 无此变量时可先删 `output_dir/dataset` 再启动 |
| 从上次 checkpoint 恢复 | 将对应 config 中 `resume` 设为 `true`，再先起 Learner、后起 Actor |
| 换数据集（offline buffer） | 修改对应 config 的 `dataset.repo_id`（如 `local/so100_demos`），仅影响离线预填充，在线数据仍写 `output_dir` |
| 全新 run（避免目录已存在报错） | 删除 `output_dir` 对应目录，或把 config 里 `output_dir` 改为新路径（如 `outputs/train/hil_online_run2`），并保持 `resume: false` |

---

## 五、推荐顺序小结

1. 确认机械臂、摄像头、手柄/主臂接好。
2. **先**在终端 1 运行 **Learner**（方式 A 或 B 任选其一）。
3. 看到 Learner 就绪后，在终端 2 运行 **Actor**。
4. 在 Actor 窗口用 L / S / ESC 控制遥操作与回合结束。
5. 训练结束后先 Ctrl+C 停 Actor，再停 Learner。

当前奖励模型已指向 50 条数据训练结果，无需再改；若只改在线 RL 的配置，只需在 **方式 A** 或 **方式 B** 的对应 JSON 里改 `dataset.repo_id`、`output_dir`、`resume` 等即可。
