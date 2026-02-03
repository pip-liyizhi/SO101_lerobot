# ACT (Action Chunking Transformer) 代码架构详解

## 📚 目录

1. [整体架构概述](#整体架构概述)
2. [模型代码架构](#模型代码架构)
3. [训练代码架构](#训练代码架构)
4. [推理代码架构](#推理代码架构)
5. [数据流图](#数据流图)

---

## 🏗️ 整体架构概述

ACT (Action Chunking Transformer) 是一个用于机器人模仿学习的Transformer模型，主要包含以下组件：

```
┌─────────────────────────────────────────────────────────────┐
│                    ACT 系统架构                               │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────┐ │
│  │   训练模块    │      │   模型模块    │      │  推理模块  │ │
│  │ lerobot_train│─────▶│ modeling_act │◀─────│lerobot_   │ │
│  │     .py      │      │     .py      │      │record.py  │ │
│  └──────────────┘      └──────────────┘      └──────────┘ │
│         │                      │                      │      │
│         ▼                      ▼                      ▼      │
│  ┌──────────────┐      ┌──────────────┐      ┌──────────┐ │
│  │   数据集      │      │   Transformer │      │  机器人   │ │
│  │  LeRobot     │      │   Encoder/    │      │ 硬件接口  │ │
│  │  Dataset     │      │   Decoder     │      │           │ │
│  └──────────────┘      └──────────────┘      └──────────┘ │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🧠 模型代码架构

### 核心类：ACTPolicy

**位置**: `lerobot/policies/act/modeling_act.py`

**作用**: ACT策略的主类，封装了模型和推理逻辑

**主要方法**:
- `__init__()`: 初始化模型
- `forward()`: 训练时的前向传播，计算loss
- `select_action()`: 推理时选择动作
- `predict_action_chunk()`: 预测动作块

### 核心类：ACT

**位置**: `lerobot/policies/act/modeling_act.py`

**作用**: ACT的神经网络模型，包含：
- VAE编码器（可选）
- 视觉编码器（ResNet backbone）
- Transformer编码器
- Transformer解码器
- 动作回归头

**数据流**:
```
输入观察 → 视觉编码器 → Transformer编码器 → Transformer解码器 → 动作输出
```

---

## 🎓 训练代码架构

### 主训练函数：train()

**位置**: `lerobot/scripts/lerobot_train.py`

**训练流程**:
1. 初始化：加载配置、设置设备、创建数据集
2. 创建模型：根据配置创建ACT策略
3. 创建优化器：AdamW优化器
4. 训练循环：
   - 从数据集采样batch
   - 前向传播计算loss
   - 反向传播计算梯度
   - 更新模型参数
5. 定期保存检查点
6. 可选：评估模型性能

### 训练步骤函数：update_policy()

**作用**: 执行单步训练更新

**流程**:
1. 设置模型为训练模式
2. 前向传播（计算loss）
3. 反向传播（计算梯度）
4. 梯度裁剪（防止梯度爆炸）
5. 优化器更新参数
6. 学习率调度器更新

---

## 🚀 推理代码架构

### 推理主函数：record()

**位置**: `lerobot/scripts/lerobot_record.py`

**推理流程**:
1. 加载训练好的模型
2. 连接机器人硬件
3. 推理循环：
   - 获取机器人观察（图像+状态）
   - 预处理观察
   - 模型预测动作
   - 后处理动作
   - 发送动作到机器人
4. 可选：保存推理数据

### 动作预测函数：predict_action()

**位置**: `lerobot/utils/control_utils.py`

**作用**: 执行单步推理

**流程**:
1. 准备观察（转换为PyTorch格式）
2. 预处理（归一化、设备转换等）
3. 模型推理（`policy.select_action()`）
4. 后处理（反归一化、格式转换）
5. 返回动作

---

## 📊 数据流图

### 训练数据流

```
数据集 → 数据加载器 → Batch → 模型前向传播 → Loss → 反向传播 → 参数更新
  │         │          │          │              │         │          │
  │         │          │          │              │         │          │
  └─────────┴──────────┴──────────┴──────────────┴─────────┴──────────┘
   (图像+状态+动作)  (8个样本)  (Transformer)  (L1+KL)  (梯度)  (优化器)
```

### 推理数据流

```
机器人观察 → 预处理 → 模型推理 → 后处理 → 机器人动作
   │          │         │          │          │
   │          │         │          │          │
图像+状态   归一化    Transformer  反归一化   关节角度
```

---

## 🔍 关键代码文件说明

### 1. modeling_act.py
- **ACTPolicy**: 策略主类
- **ACT**: 核心神经网络模型
- **ACTEncoder/ACTDecoder**: Transformer编码器和解码器
- **ACTTemporalEnsembler**: 时间集成器（可选）

### 2. lerobot_train.py
- **train()**: 主训练函数
- **update_policy()**: 单步训练更新

### 3. lerobot_record.py
- **record()**: 主记录/推理函数
- **record_loop()**: 推理循环

### 4. control_utils.py
- **predict_action()**: 动作预测函数

---

## 📝 详细代码注释文件

我已经创建了以下详细的中文注释版本：

1. **`ACT模型代码详解_中文注释.py`** - ACT模型架构的完整中文注释
   - ACTPolicy类：策略主类
   - ACT类：核心神经网络
   - ACTEncoder/ACTDecoder：Transformer编码器和解码器
   - ACTTemporalEnsembler：时间集成器

2. **`ACT训练代码详解_中文注释.py`** - 训练流程的完整中文注释
   - train()函数：主训练函数
   - update_policy()函数：单步训练更新

3. **`ACT推理代码详解_中文注释.py`** - 推理流程的完整中文注释
   - record()函数：推理主函数
   - record_loop()函数：推理循环
   - predict_action()函数：动作预测

## 🔍 关键概念详解

### 1. 动作块（Action Chunking）

ACT的核心思想是预测**动作块**而不是单个动作：

- **chunk_size**: 动作块大小（如100）
- **n_action_steps**: 实际执行的动作步数（如100）
- **优势**: 
  - 提高效率：模型每n步预测一次
  - 提高稳定性：预测的动作序列更连贯

### 2. VAE（变分自编码器）

ACT使用VAE来学习动作的潜在表示：

- **训练时**: 
  - VAE编码器将真实动作序列编码为潜在变量
  - 潜在变量作为条件输入到Transformer
  - 计算KL散度损失，确保潜在变量接近标准正态分布
  
- **推理时**:
  - 不使用VAE编码器
  - 潜在变量设为全零
  - Transformer直接生成动作

### 3. Transformer架构

ACT使用标准的Transformer架构：

- **编码器**: 处理观察（图像+状态+潜在变量）
- **解码器**: 生成动作序列
- **交叉注意力**: 解码器关注编码器输出

### 4. 视觉编码器

使用预训练的ResNet作为视觉编码器：

- **backbone**: ResNet18（可配置）
- **特征提取**: 提取layer4的特征图
- **位置编码**: 2D正弦位置编码，为每个像素位置编码

## 📊 数据格式

### 训练时Batch格式

```python
batch = {
    "observation.images.front": Tensor,  # (B, C, H, W)
    "observation.images.side": Tensor,  # (B, C, H, W)
    "observation.images.top": Tensor,   # (B, C, H, W)
    "observation.state": Tensor,        # (B, state_dim)
    "action": Tensor,                   # (B, chunk_size, action_dim)
    "action_is_pad": Tensor,            # (B, chunk_size) bool
}
```

### 推理时观察格式

```python
observation = {
    "observation.images.front": np.ndarray,  # (H, W, C) uint8
    "observation.images.side": np.ndarray,  # (H, W, C) uint8
    "observation.images.top": np.ndarray,   # (H, W, C) uint8
    "observation.state": np.ndarray,        # (state_dim,) float32
}
```

## 🎯 训练流程详解

### 完整训练步骤

1. **初始化阶段**
   - 加载配置
   - 创建数据集
   - 创建模型
   - 创建优化器

2. **训练循环**（重复80,000次）
   - 采样batch（8个样本）
   - 前向传播（计算loss）
   - 反向传播（计算梯度）
   - 梯度裁剪
   - 更新参数
   - 更新学习率

3. **定期操作**
   - 每200步：记录日志
   - 每20,000步：保存检查点
   - 每20,000步：评估模型（如果配置）

## 🚀 推理流程详解

### 完整推理步骤

1. **初始化阶段**
   - 加载训练好的模型
   - 连接机器人硬件
   - 创建预处理/后处理管道

2. **推理循环**（每1/30秒）
   - 获取机器人观察
   - 预处理观察
   - 模型预测动作
   - 后处理动作
   - 发送动作到机器人
   - 保存数据（如果记录）

3. **动作队列管理**
   - 模型预测动作块（100个动作）
   - 放入队列
   - 每次从队列取出1个动作执行
   - 队列空时，重新预测

## 💡 关键设计决策

### 1. 为什么使用动作块？

- **效率**: 减少模型调用次数
- **稳定性**: 预测的动作序列更连贯
- **实时性**: 即使模型推理较慢，也能保持控制频率

### 2. 为什么使用VAE？

- **正则化**: KL散度损失防止过拟合
- **泛化**: 学习动作的潜在表示，提高泛化能力
- **可选**: 可以关闭VAE，直接训练

### 3. 为什么使用Transformer？

- **长距离依赖**: 能够处理长序列
- **多模态融合**: 可以同时处理图像和状态
- **灵活性**: 可以处理不同数量的摄像头

## 📚 参考资源

- **论文**: Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware
- **原始代码**: https://github.com/tonyzhaozh/act
- **LeRobot文档**: https://huggingface.co/docs/lerobot
