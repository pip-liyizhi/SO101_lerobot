# 数据集管理说明

## 📁 数据集目录结构

### 手动采集的数据集（用于训练）
**命名规则：** `seeedstudio123/task_<任务名称>` 或 `seeedstudio123/task_<任务名称>_round_XXX`

**示例：**
- `seeedstudio123/task_pick_and_place` - 单次采集的任务数据集
- `seeedstudio123/task_pick_and_place_round_001` - 第1轮数据
- `seeedstudio123/task_pick_and_place_round_002` - 第2轮数据
- `seeedstudio123/task_grab_cube_round_001` - 抓取立方体任务第1轮

**存储位置：** `~/.cache/huggingface/lerobot/seeedstudio123/task_*`

### 推理时产生的数据集（仅用于评估）
**命名规则：** `seeedstudio123/inference_eval_tmp` 或 `seeedstudio123/inference_<任务名称>_<时间戳>`

**示例：**
- `seeedstudio123/inference_eval_tmp` - 推理评估数据集（会被自动覆盖）
- `seeedstudio123/inference_pick_and_place_20260123` - 带时间戳的推理数据集

**存储位置：** `~/.cache/huggingface/lerobot/seeedstudio123/inference_*`

## 🚀 使用方法

### 1. 采集新任务数据（单次）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/record_new_task.sh <任务名称> [回合数] [任务描述] [每回合时长] [重置时间]
```

**示例：**
```bash
# 采集"抓取立方体"任务，25回合，每回合30秒
./my_scripts/record_new_task.sh grab_cube 25 "Grab the black cube" 30 5

# 采集"放置物体"任务，使用默认参数
./my_scripts/record_new_task.sh place_object
```

### 2. 采集新任务数据（多轮）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/record_multi_rounds_new_task.sh <任务名称> [轮数] [每轮回合数] [任务描述]
```

**示例：**
```bash
# 采集5轮数据，每轮25回合
./my_scripts/record_multi_rounds_new_task.sh pick_and_place 5 25 "Pick and place the cube"
```

### 3. 运行推理（自动使用推理数据集路径）

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
./my_scripts/inference_model.sh
```

推理时产生的数据会自动保存到 `inference_eval_tmp`，不会与手动采集的数据混淆。

## 📋 数据集命名规范

### 任务名称建议
- 使用小写字母和下划线：`pick_and_place`, `grab_cube`, `stack_blocks`
- 避免空格和特殊字符
- 名称要清晰描述任务内容

### 数据集ID格式
- **手动采集：** `seeedstudio123/task_<任务名称>` 或 `seeedstudio123/task_<任务名称>_round_XXX`
- **推理评估：** `seeedstudio123/inference_*`

## ⚠️ 注意事项

1. **不要混淆数据集类型**
   - 手动采集的数据集用于训练模型
   - 推理产生的数据集仅用于评估，不要用于训练

2. **数据集目录管理**
   - 手动采集的数据集会提示是否删除已存在的目录
   - 推理数据集会自动覆盖 `inference_eval_tmp`

3. **多轮数据采集**
   - 每轮数据独立存储，便于管理和合并
   - 可以使用 `lerobot-edit-dataset` 合并多轮数据

## 🔄 合并多轮数据用于训练

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

# 合并多轮数据
HF_HUB_OFFLINE=1 python -m lerobot.scripts.lerobot_edit_dataset \
  --repo_id seeedstudio123/task_pick_and_place_merged \
  --operation.type merge \
  --operation.repo_ids "['seeedstudio123/task_pick_and_place_round_001','seeedstudio123/task_pick_and_place_round_002',...]"
```

## 📊 数据集位置总结

```
~/.cache/huggingface/lerobot/seeedstudio123/
├── task_*                    # 手动采集的训练数据集
│   ├── task_pick_and_place/
│   ├── task_pick_and_place_round_001/
│   └── task_pick_and_place_round_002/
└── inference_*               # 推理时产生的评估数据集
    └── inference_eval_tmp/
```
