# 动作值单位分析

## 问题描述

Pi0.5 输出的动作值与 SO101 期望的动作值单位可能不匹配，导致机械臂抖动。

## SO101Follower 期望的动作值单位

### 1. 归一化模式

根据 `use_degrees` 配置：
- **`use_degrees=False`（默认）**：
  - 使用 `RANGE_M100_100`
  - 期望动作值在 **[-100, 100]** 范围内（归一化值）
  - `_unnormalize` 会将其转换为电机原始位置值（根据 range_min 和 range_max）

- **`use_degrees=True`**：
  - 使用 `DEGREES`
  - 期望动作值是角度（度）
  - `_unnormalize` 会将其转换为电机原始位置值

- **gripper**：
  - 使用 `RANGE_0_100`
  - 期望动作值在 **[0, 100]** 范围内

### 2. send_action 的行为

```python
def send_action(self, action: dict[str, Any]) -> dict[str, Any]:
    goal_pos = {key.removesuffix(".pos"): val for key, val in action.items() if key.endswith(".pos")}
    
    # 如果设置了 max_relative_target，会限制相对变化量
    if self.config.max_relative_target is not None:
        present_pos = self.bus.sync_read("Present_Position")
        goal_present_pos = {key: (g_pos, present_pos[key]) for key, g_pos in goal_pos.items()}
        goal_pos = ensure_safe_goal_position(goal_present_pos, self.config.max_relative_target)
    
    # 发送目标位置到电机
    self.bus.sync_write("Goal_Position", goal_pos)
```

**关键点**：
- `send_action` 接收的是**绝对目标位置**（归一化后的值）
- `ensure_safe_goal_position` 计算 `diff = goal_pos - present_pos`，说明输入是绝对位置
- `_unnormalize` 会将归一化值转换为电机原始位置值

## Pi0.5 输出的动作值单位

### 1. 归一化方式

Pi0.5 使用 `QUANTILES` 归一化：
- 训练时：动作值被归一化到 **[-1, 1]** 范围（使用 q01 和 q99）
- 推理时：`unnormalizer_processor` 会反归一化
- 反归一化公式：`(tensor + 1.0) * denom / 2.0 + q01`
- 反归一化后的值在 `[q01, q99]` 范围内

### 2. 实际输出值

从日志看，动作值在 **0.5-1.2** 范围内，这说明：
- 如果训练数据使用 `RANGE_M100_100`，q01 和 q99 应该接近 -100 和 100
- 但实际输出在 0.5-1.2，说明可能：
  a) 训练数据使用的不是 `RANGE_M100_100`
  b) 或者动作值是相对动作（delta），需要累积
  c) 或者动作值单位是其他（如弧度、归一化的相对位置等）

## 问题分析

### 可能的情况

1. **单位不匹配**：
   - Pi0.5 训练数据可能使用其他单位（如弧度、相对位置等）
   - SO101 期望 `RANGE_M100_100`（[-100, 100]）
   - 需要找到正确的转换关系

2. **相对动作 vs 绝对位置**：
   - 如果 Pi0.5 输出的是相对动作（delta），需要累积：`goal = current + delta`
   - 但 `send_action` 期望绝对位置

3. **归一化统计信息缺失**：
   - 需要检查训练数据集的 q01 和 q99 统计信息
   - 这些信息通常在 `stats.json` 文件中

## 当前临时方案

在 `patch_action_debug.py` 中：
- 将模型输出视为 **相对增量（delta）**，叠加到当前关节位置
- 增量缩放：`DELTA_SCALE = 2.0`（归一化单位）
- 增量裁剪：`DELTA_CLIP = 3.0`（归一化单位）
- 若 `max_relative_target` 未设置，自动设置为 `3.0` 限制单步相对变化

**注意**：这是临时方案，用于减少来回晃动并让动作更连贯，但仍可能不是最终正确的单位映射。

## 建议的解决方案

1. **检查 Pi0.5 训练数据集的统计信息**：
   - 查找 `stats.json` 文件
   - 检查动作值的 q01 和 q99
   - 确认训练数据使用的动作空间单位

2. **检查 Pi0.5 训练代码**：
   - 查看 OpenPI 仓库的文档
   - 确认训练时使用的动作空间单位

3. **正确的单位转换**：
   - 如果训练数据使用 `RANGE_M100_100`，反归一化后应该在 [-100, 100]
   - 如果训练数据使用其他单位，需要找到正确的转换公式

4. **相对动作处理**：
   - 如果 Pi0.5 输出相对动作，需要累积：`goal = current + delta`
   - 然后转换为 SO101 期望的归一化值

## 下一步

1. 查找 Pi0.5 训练数据集的统计信息
2. 检查 OpenPI 文档，确认动作空间单位
3. 根据实际情况调整动作缩放和转换逻辑
