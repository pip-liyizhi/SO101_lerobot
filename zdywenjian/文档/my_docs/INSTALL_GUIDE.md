# 环境安装指南

由于系统缺少必要的 Python 工具，请按照以下步骤手动安装环境。

## 选项 1: 安装系统依赖（推荐）

如果你有 sudo 权限，运行：

```bash
# 安装 Python 虚拟环境支持
sudo apt update
sudo apt install -y python3.12-venv python3-pip

# 然后运行安装脚本
cd lerobot
./setup_env.sh
```

## 选项 2: 使用 Conda（如果有）

```bash
# 创建 conda 环境
conda create -n lerobot python=3.10 -y
conda activate lerobot

# 安装依赖
cd lerobot
pip install -e ".[pi]"
```

## 选项 3: 手动安装 pip

```bash
# 下载 get-pip.py
curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py

# 安装 pip（用户级别）
python3 get-pip.py --user

# 添加到 PATH
export PATH=$HOME/.local/bin:$PATH

# 然后安装 LeRobot
pip install --user lerobot[pi]
```

## 选项 4: 使用 Docker（如果有 Docker）

```bash
# 使用 LeRobot 官方 Docker 镜像
docker pull lerobot/lerobot:latest
docker run -it --gpus all lerobot/lerobot:latest
```

## 验证安装

安装完成后，运行：

```bash
# 测试环境
python my_scripts/test_pi05_env.py

# 或直接测试推理
python my_scripts/test_pi05_inference.py
```

## 需要帮助？

如果遇到问题，请：
1. 检查 Python 版本: `python3 --version`
2. 检查 pip 是否可用: `python3 -m pip --version`
3. 查看错误日志
4. 参考 [官方安装文档](https://huggingface.co/docs/lerobot/installation)
