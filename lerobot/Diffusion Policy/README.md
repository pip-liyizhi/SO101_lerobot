# Diffusion Policy 部署（LeRobot 方式）

本目录按 LeRobot 的部署方式复现 **Diffusion Policy**（[论文](https://huggingface.co/papers/2303.04137)），配置到可训练为止。

## 环境依赖

- **Python 环境**：使用 `lerobot_upstream_ws` 下的 `venv_gpu`（已安装 `lerobot`，内含 diffusion 策略）。
- **路径约定**：本目录位于 `project/lerobot/Diffusion Policy/`，训练脚本会自动定位 `project/lerobot_upstream_ws` 并激活其虚拟环境。

无需在本目录单独建虚拟环境；与 ACT / Pi0.5 共用同一套环境即可。

## 快速开始（训练）

1. **设置数据集**（与 ACT 相同格式的 LeRobot 数据集；**所有相机图像尺寸需一致**）：
   ```bash
   export DATASET_REPO_ID=seeedstudio123/task_Straighten_the_blue_cup_11rounds_clean
   ```
   或使用你自己的 `HF_USER/your_dataset`。  
   **首次验证**可先用单相机数据集：`export DATASET_REPO_ID=lerobot/diffusion_pusht`（PushT 单相机）。

2. **运行训练**（在任意目录执行均可，脚本会切到工作空间）：
   ```bash
   cd "/home/leaprobotics002/project/lerobot/Diffusion Policy"
   ./train_diffusion.sh
   ```

3. **可选：自定义步数、batch、任务名**：
   ```bash
   STEPS=80000 BATCH_SIZE=16 JOB_NAME=diffusion_my_task ./train_diffusion.sh
   ```

4. **输出**：  
   默认保存在 `lerobot/Diffusion Policy/output/`，或通过环境变量 `OUTPUT_DIR` 指定。checkpoint 与 ACT 类似，含 `config.json`、`model.safetensors`、preprocessor/postprocessor 等。

## 与 ACT 的差异（简要）

| 项目       | ACT        | Diffusion Policy                    |
|------------|------------|-------------------------------------|
| 策略类型   | `--policy.type=act` | `--policy.type=diffusion`     |
| 动作生成   | 自回归 chunk | 扩散去噪（DDPM/DDIM）              |
| 典型超参   | chunk_size 等 | horizon, n_action_steps, num_train_timesteps 等 |

数据集格式一致：`observation.images.*`、`observation.state`、`action`，可与现有 SO101/ALOHA 数据共用。

## 可选：在 lerobot_upstream_ws 下直接调用

若希望与 `my_scripts/train_act_optimized_for_dual_training.sh` 一样在 workspace 根目录跑：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
export DATASET_REPO_ID=seeedstudio123/task_Straighten_the_blue_cup_11rounds_clean

HF_HUB_OFFLINE=1 python my_scripts/lerobot_train_enhanced.py \
  --dataset.repo_id="$DATASET_REPO_ID" \
  --dataset.video_backend=pyav \
  --policy.type=diffusion \
  --policy.device=cuda \
  --policy.push_to_hub=false \
  --output_dir=outputs/train/diffusion_so101 \
  --job_name=diffusion_so101 \
  --steps=50000 \
  --batch_size=32
```

## 扩散相关主要参数（LeRobot DiffusionConfig）

可在 `train_diffusion.sh` 末尾通过 `"$@"` 传入，或直接改脚本：

- `--policy.horizon`：一次预测的动作步数（默认 16）
- `--policy.n_action_steps`：每轮推理执行步数（默认 8）
- `--policy.diffusion_step_embed_dim`：时间步嵌入维度（默认 128）
- `--policy.num_train_timesteps`：前向扩散步数（默认 100）
- `--policy.noise_scheduler_type`：DDPM 或 DDIM
- `--policy.down_dims`：Unet 下采样维度，如 `"[512,1024,2048]"`

## 数据集要求

- 与 ACT 相同：需包含 `observation.images.*`、`observation.state`、`action`。
- **所有相机图像尺寸必须一致**。若数据集存在多相机且分辨率不同（如 `observation.images.top` 与 `observation.images.front` 尺寸不同），会报错。可选用单相机数据集，或预处理为统一分辨率后再训练。

## 故障排查

- **找不到 lerobot_upstream_ws**：确认目录结构为 `project/lerobot/Diffusion Policy` 与 `project/lerobot_upstream_ws` 同级。
- **No module named 'lerobot'**：在 `lerobot_upstream_ws` 下执行 `source venv_gpu/bin/activate` 后再运行脚本。
- **CUDA out of memory**：减小 `BATCH_SIZE`（如 8 或 16），或减小 `--policy.horizon`。
- **"does not match ... we expect all image shapes to match"**：当前数据集中多相机图像尺寸不一致，请使用单相机或统一图像尺寸的数据集。

环境配置到可训练后，只需设置 `DATASET_REPO_ID`（并确保数据集满足上述要求）并执行 `./train_diffusion.sh` 即可开始训练。

---

## 使用 9 个 round 本地数据集（merge_9rounds_and_train.sh）

若数据在本地缓存目录：

- `~/.cache/huggingface/lerobot/seeedstudio123/diffusion/my_dataset_round_001` … `my_dataset_round_009`

可一键完成「格式修正 → 合并 → 训练」：

```bash
cd "/home/leaprobotics002/project/lerobot/Diffusion Policy"
./merge_9rounds_and_train.sh
```

脚本会依次：

1. **fix_episodes_keys.py**：将 9 个 round 的 episodes 列名从 `front`/`side`/`top` 改为与 `info.json` 一致的 `base_0_rgb`/`left_wrist_0_rgb`/`right_wrist_0_rgb`。
2. **合并**：用 LeRobot `aggregate_datasets` 将 9 个数据集合并为 `diffusion_aggregated_9rounds`。
3. **fix_aggregated_***：修正合并后 meta（stats 键名、state/action 32 维统计、info 中视频 `names`）。
4. **训练**：用 `lerobot_train_enhanced.py` + `policy.type=diffusion` 在合并数据上训练；多相机分辨率不一致时会自动应用 224×224 resize 补丁。

可选环境变量：`STEPS=80000`、`BATCH_SIZE=16`、`OUTPUT_DIR=...`。若已存在合并目录需重新合并，请先删除 `.../diffusion/diffusion_aggregated_9rounds` 再运行。

---

## 从 checkpoint 接着训（resume）

**说明**：默认 `save_freq=20000`，只有到 2 万步才会保存 checkpoint。若上次训练在 2 万步前就停了，不会产生可 resume 的 checkpoint。

1. **先跑出 checkpoint**（建议每 5000 步保存一次）：
   ```bash
   cd "/home/leaprobotics002/project/lerobot/Diffusion Policy"
   ./run_train_9rounds_with_early_save.sh
   ```
   跑满 5000 步后会在 `output/.../checkpoints/005000/` 下生成 `pretrained_model/`、`training_state/`。

2. **从该 checkpoint 接着训**：
   ```bash
   export CHECKPOINT_DIR="/home/leaprobotics002/project/lerobot/Diffusion Policy/output/diffusion_9rounds_<RUN_ID>/checkpoints/005000"
   ./resume_diffusion_train.sh
   ```
   把 `<RUN_ID>` 换成你实际输出目录里的时间戳（如 `20260129_140307`）。
