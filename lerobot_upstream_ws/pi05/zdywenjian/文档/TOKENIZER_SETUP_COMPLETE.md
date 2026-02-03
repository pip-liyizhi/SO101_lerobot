# Tokenizer 设置完成

## ✅ 已完成的工作

1. **Tokenizer 文件已正确放置**
   - 位置：`~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main/`
   - 文件列表：
     - `tokenizer.json` (17.5 MB)
     - `tokenizer_config.json` (40 KB)
     - `special_tokens_map.json` (607 bytes)
     - `tokenizer.model` (4.1 MB)
   - 符号链接 `latest` 已创建

2. **验证结果**
   - Tokenizer 可以成功加载（使用本地路径）
   - 词汇表大小：257,153

3. **部署脚本已更新**
   - `deploy_pi05_with_camera.py` 已添加离线环境变量设置
   - 自动设置 `HF_HUB_OFFLINE=1` 和 `TRANSFORMERS_OFFLINE=1`

## 🔧 使用方法

### 方法 1：使用部署脚本（推荐）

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

### 方法 2：手动设置环境变量

如果直接使用 `lerobot-record` 命令，需要先设置环境变量：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1

lerobot-record \
    --robot.type=so101_follower \
    --robot.port=/dev/ttyACM0 \
    --robot.id=my_so101_follower \
    --robot.cameras="{base_0_rgb: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}, left_wrist_0_rgb: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}, right_wrist_0_rgb: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}}" \
    --policy.path=models/pi05_base \
    --policy.device=cuda \
    --dataset.repo_id=temp/eval_pi05_inference \
    --dataset.root=/tmp/pi05_inference \
    --dataset.fps=10 \
    --dataset.num_episodes=1 \
    --dataset.single_task="Pick up the block"
```

## ⚠️ 重要提示

1. **离线模式**：由于网络限制，必须使用离线模式。部署脚本会自动设置环境变量。

2. **Tokenizer 加载**：即使设置了 `local_files_only=True`，transformers 库仍可能尝试联网。设置 `HF_HUB_OFFLINE=1` 可以强制离线模式。

3. **机械臂控制**：部署命令会实际控制机械臂。请确保：
   - 机械臂周围安全，无障碍物
   - 准备好按 `Ctrl+C` 紧急停止
   - 已明确同意启动机械臂控制

## 🔍 验证 Tokenizer

运行验证脚本：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
python zdywenjian/scripts/verify_tokenizer.py
```

## 📝 下一步

现在可以开始部署 Pi0.5 推理了。如果遇到任何问题，请检查：

1. Tokenizer 文件是否完整（运行 `zdywenjian/scripts/verify_tokenizer.py`）
2. 环境变量是否设置（部署脚本会自动设置）
3. 模型路径是否正确（`models/pi05_base`）
4. SO101 校准文件是否存在（`my_so101_follower`）
