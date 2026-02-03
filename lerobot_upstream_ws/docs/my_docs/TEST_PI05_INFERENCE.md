# Pi 0.5 推理测试指南

本指南帮助你测试 Pi 0.5 的推理功能，确保环境配置正确。

## 🚀 快速测试（推荐）

使用一键测试脚本，自动安装环境并测试推理：

```bash
cd lerobot
chmod +x scripts/quick_test_pi05.sh
./scripts/quick_test_pi05.sh
```

这个脚本会：
1. 检查并安装基础环境
2. 安装 Pi 0.5 依赖
3. 检查 Hugging Face Hub 登录
4. 运行推理测试

## 📝 手动测试步骤

### 步骤 1: 安装环境

```bash
cd lerobot

# 安装基础环境
./setup_env.sh
source venv/bin/activate

# 安装 Pi 0.5 依赖
chmod +x scripts/setup_pi05.sh
./scripts/setup_pi05.sh
```

### 步骤 2: 配置 Hugging Face Hub

```bash
# 登录（需要 token: https://huggingface.co/settings/tokens）
huggingface-cli login --token YOUR_TOKEN

# 验证
huggingface-cli whoami
```

### 步骤 3: 运行环境测试

```bash
# 测试环境配置
python my_scripts/test_pi05_env.py
```

### 步骤 4: 测试推理功能

```bash
# 测试推理（使用模拟数据）
python my_scripts/test_pi05_inference.py
```

这个脚本会：
- ✓ 加载预训练模型 `lerobot/pi05_base`
- ✓ 创建模拟观察数据
- ✓ 执行单次推理
- ✓ 执行批量推理
- ✓ 验证推理输出

### 步骤 5: 运行推理循环（可选）

```bash
# 使用模拟机器人运行推理循环
python my_scripts/run_pi05_inference.py \
    --policy_path=lerobot/pi05_base \
    --device=cuda \
    --num_steps=100 \
    --frequency=10.0 \
    --robot_type=mock
```

## ✅ 预期输出

### 成功的环境测试输出

```
============================================================
Pi 0.5 环境测试
============================================================

测试 Python 包导入...
✓ lerobot 导入成功
✓ Pi05Policy 导入成功
✓ PyTorch 版本: 2.x.x
✓ Hugging Face Hub 可用

测试 CUDA...
✓ CUDA 可用
  设备名称: NVIDIA GeForce RTX 3090
  CUDA 版本: 11.8
  显存: 24.0 GB

测试预训练模型访问...
✓ 可以访问预训练模型: lerobot/pi05_base

测试 CLI 工具...
✓ lerobot-train 可用
✓ lerobot-record 可用
...
```

### 成功的推理测试输出

```
============================================================
Pi 0.5 推理测试
============================================================

测试 Pi 0.5 模型加载
✓ Pi05Policy 模块导入成功

正在加载预训练模型: lerobot/pi05_base
✓ 模型加载成功: lerobot/pi05_base

使用设备: cuda
  GPU: NVIDIA GeForce RTX 3090
  显存: 24.0 GB

============================================================
测试 Pi 0.5 推理
============================================================
✓ 模型已移动到设备: cuda

创建模拟观察数据...
✓ 观察数据创建成功
  - 图像形状: (224, 224, 3)
  - 状态形状: (7,)
  - 指令: Pick up the block

执行推理...
✓ 推理成功！
  - 动作形状: (7,)
  - 动作范围: [-1.234, 1.567]
  - 动作示例: [0.123, -0.456, 0.789, ...]

🎉 所有推理测试通过！Pi 0.5 可以正常进行推理。
```

## 🔧 故障排查

### 问题 1: 模型加载失败

**错误**: `OSError: lerobot/pi05_base is not a local folder and is not a valid model identifier`

**解决**:
```bash
# 确保已登录 Hugging Face Hub
huggingface-cli login --token YOUR_TOKEN

# 验证登录
huggingface-cli whoami
```

### 问题 2: CUDA 内存不足

**错误**: `RuntimeError: CUDA out of memory`

**解决**:
- 使用 CPU: `--device=cpu`
- 关闭其他占用显存的程序
- 使用更小的批次大小

### 问题 3: 导入错误

**错误**: `ModuleNotFoundError: No module named 'lerobot.common.policies.pi05'`

**解决**:
```bash
cd lerobot
pip install -e ".[pi]"
```

### 问题 4: 网络问题

**错误**: 下载模型时超时

**解决**:
```bash
# 设置镜像或使用代理
export HF_ENDPOINT=https://hf-mirror.com
```

## 📊 性能基准

在标准配置下的预期性能：

| 配置 | 推理时间 | 备注 |
|------|---------|------|
| CUDA (RTX 3090) | ~50-100ms | 单次推理 |
| CUDA (RTX 3090) | ~10-20ms | 批量推理 (batch=8) |
| CPU (i7-9700K) | ~500-1000ms | 单次推理（较慢） |

## 🎯 下一步

推理测试成功后，你可以：

1. **准备数据集**: 使用 `lerobot-record` 录制训练数据
2. **训练模型**: 使用 `scripts/train_pi05.py` 训练自定义模型
3. **部署到硬件**: 连接真实机器人进行部署
4. **评估性能**: 使用 `scripts/eval_pi05.py` 评估模型

## 📚 参考

- [Pi 0.5 部署指南](./PI05_DEPLOYMENT.md)
- [Pi 0.5 快速开始](./PI05_QUICKSTART.md)
- [官方文档](https://huggingface.co/docs/lerobot/pi05)
