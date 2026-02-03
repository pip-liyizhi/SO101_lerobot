# LeRobot 环境配置指南

基于 [LeRobot 官方文档](https://huggingface.co/docs/lerobot/il_robots) 的完整环境配置指南。

## 📋 目录

1. [快速安装](#快速安装)
2. [详细配置步骤](#详细配置步骤)
3. [验证安装](#验证安装)
4. [常见问题](#常见问题)

## 🚀 快速安装

### 1. 运行自动安装脚本

```bash
cd lerobot
chmod +x setup_env.sh
./setup_env.sh
```

脚本会自动：
- 创建 Python 虚拟环境
- 安装系统依赖（FFmpeg, cmake 等）
- 安装 PyTorch（根据 CUDA 版本自动选择）
- 克隆并安装 LeRobot（包含 Pi 0.5 支持）
- 安装额外依赖（transformers, wandb, rerun 等）

### 2. 配置 Hugging Face Hub

```bash
# 激活虚拟环境
source venv/bin/activate

# 配置 Hugging Face Hub
chmod +x scripts/setup_hf_hub.sh
./scripts/setup_hf_hub.sh

# 或手动登录
huggingface-cli login --token YOUR_TOKEN
```

获取 token: https://huggingface.co/settings/tokens

### 3. 配置 Wandb（可选，用于训练可视化）

```bash
chmod +x scripts/setup_wandb.sh
./scripts/setup_wandb.sh

# 或手动登录
wandb login
```

获取 API key: https://wandb.ai/authorize

## 📝 详细配置步骤

### 系统要求

- **操作系统**: Ubuntu 20.04+ 或 macOS
- **Python**: 3.10+
- **GPU**: 推荐 NVIDIA GPU（CUDA 11.8+ 或 12.1+）用于训练
- **FFmpeg**: 6.1.1+（用于视频处理）

### 步骤 1: 安装系统依赖

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    cmake \
    pkg-config \
    python3-dev \
    ffmpeg \
    git
```

**macOS:**
```bash
brew install cmake ffmpeg
```

### 步骤 2: 创建虚拟环境

```bash
cd lerobot
python3 -m venv venv
source venv/bin/activate
```

### 步骤 3: 安装 PyTorch

**CUDA 12.1:**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**CUDA 11.8:**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**CPU 版本:**
```bash
pip install torch torchvision torchaudio
```

### 步骤 4: 安装 LeRobot

**从源码安装（推荐）:**
```bash
git clone https://github.com/huggingface/lerobot.git lerobot
cd lerobot
pip install -e ".[pi]"  # 包含 Pi 0.5 支持
cd ..
```

**从 PyPI 安装:**
```bash
pip install lerobot[pi]
```

### 步骤 5: 安装额外依赖

```bash
pip install transformers accelerate datasets
pip install wandb rerun-sdk huggingface-hub
```

### 步骤 6: 配置 Hugging Face Hub

```bash
# 获取 token: https://huggingface.co/settings/tokens
huggingface-cli login --token YOUR_TOKEN --add-to-git-credential

# 验证登录
huggingface-cli whoami
```

### 步骤 7: 配置 Wandb（可选）

```bash
wandb login
# 输入 API key: https://wandb.ai/authorize
```

## ✅ 验证安装

### 检查 Python 包

```bash
source venv/bin/activate
python3 -c "import lerobot; print('✓ LeRobot 安装成功')"
python3 -c "import torch; print(f'✓ PyTorch: {torch.__version__}')"
python3 -c "import torch; print(f'✓ CUDA 可用: {torch.cuda.is_available()}')"
```

### 检查 CLI 工具

```bash
lerobot-info          # 显示 LeRobot 信息
lerobot-train --help  # 训练命令
lerobot-record --help # 录制命令
lerobot-eval --help   # 评估命令
```

### 快速验证脚本

```bash
chmod +x scripts/quick_start.sh
./scripts/quick_start.sh
```

## 🔧 常见问题

### 1. FFmpeg 问题

**问题**: `FFmpeg not found` 或编码器错误

**解决**:
```bash
# 通过 conda 安装（推荐）
conda install -c conda-forge ffmpeg=6.1.1

# 或从源码编译（如果需要 libsvtav1 编码器）
```

### 2. CUDA 版本不匹配

**问题**: PyTorch 无法使用 CUDA

**解决**:
```bash
# 检查 CUDA 版本
nvidia-smi

# 安装对应版本的 PyTorch
# CUDA 12.1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. Hugging Face Hub 登录失败

**问题**: `Authentication failed`

**解决**:
```bash
# 检查 token 是否正确
echo $HUGGINGFACE_TOKEN

# 重新登录
huggingface-cli login --token YOUR_TOKEN --add-to-git-credential
```

### 4. Wandb 连接问题

**问题**: `wandb: Network error`

**解决**:
```bash
# 检查网络连接
wandb status

# 重新登录
wandb login
```

### 5. 权限问题

**问题**: `Permission denied` 运行脚本时

**解决**:
```bash
chmod +x setup_env.sh
chmod +x scripts/*.sh
chmod +x scripts/*.py
```

## 📚 下一步

安装完成后，参考以下文档：

1. **机器人设置和校准**: 根据你的硬件类型，参考相应的机器人设置指南
2. **数据录制**: [录制数据集教程](https://huggingface.co/docs/lerobot/il_robots#record-a-dataset)
3. **模型训练**: [训练策略教程](https://huggingface.co/docs/lerobot/il_robots#train-a-policy)
4. **模型评估**: [评估和推理教程](https://huggingface.co/docs/lerobot/il_robots#run-inference-and-evaluate-your-policy)

## 🔗 参考资源

- [LeRobot 官方文档](https://huggingface.co/docs/lerobot)
- [模仿学习教程](https://huggingface.co/docs/lerobot/il_robots)
- [GitHub 仓库](https://github.com/huggingface/lerobot)
- [Discord 社区](https://discord.com/invite/s3KuuzsPFb)
