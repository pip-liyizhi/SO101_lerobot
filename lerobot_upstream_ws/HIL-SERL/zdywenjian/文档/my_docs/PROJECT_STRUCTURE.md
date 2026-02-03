# 项目结构说明

## 📁 目录结构

```
project/
├── lerobot/                    # LeRobot 项目主目录
│   ├── lerobot/               # LeRobot 源代码（通过 setup_env.sh 自动克隆）
│   │   ├── src/
│   │   ├── setup.py
│   │   └── ...
│   ├── scripts/               # 训练和部署脚本
│   │   ├── train_act.py       # ACT 模型训练
│   │   ├── train_pi05.py      # Pi 0.5 模型训练
│   │   ├── deploy_model.py    # 模型部署到硬件
│   │   ├── eval_model.py      # 模型评估
│   │   ├── quick_start.sh     # 快速验证脚本
│   │   └── config_example.yaml # 配置文件示例
│   ├── outputs/               # 训练输出目录（自动创建）
│   │   └── train/
│   │       ├── act/           # ACT 模型输出
│   │       └── pi05/          # Pi 0.5 模型输出
│   ├── venv/                  # Python 虚拟环境（通过 setup_env.sh 创建）
│   ├── setup_env.sh           # 环境安装脚本
│   ├── requirements.txt       # Python 依赖
│   ├── README.md              # 详细文档
│   ├── QUICKSTART.md          # 快速开始指南
│   └── .gitignore            # Git 忽略文件
└── vla/                       # VLA 相关项目（独立文件夹）
```

## 🎯 使用说明

### 1. 环境安装

在 `lerobot` 目录下运行：

```bash
cd lerobot
chmod +x setup_env.sh
./setup_env.sh
```

这会：
- 创建虚拟环境 `venv/`
- 克隆 LeRobot 源代码到 `lerobot/lerobot/`
- 安装所有依赖

### 2. 训练模型

所有脚本都在 `my_scripts/` 目录下，需要在 `lerobot` 目录下运行：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/train_act.py --dataset.repo_id your_dataset
```

### 3. 模型输出

训练好的模型会保存在 `lerobot/outputs/train/` 目录下：
- ACT 模型：`outputs/train/act/`
- Pi 0.5 模型：`outputs/train/pi05/`

### 4. 部署模型

```bash
cd lerobot
source venv/bin/activate
python my_scripts/deploy_model.py --policy_path outputs/train/act/checkpoint-100000
```

## 📝 注意事项

1. **路径引用**：所有脚本中的路径都是相对于 `lerobot` 目录的
2. **LeRobot 源代码**：位于 `lerobot/lerobot/`，不要手动修改
3. **虚拟环境**：始终在 `lerobot` 目录下激活虚拟环境
4. **输出目录**：模型输出会自动创建在 `outputs/` 目录下

## 🔄 与外部目录的关系

- `project/vla/`：独立的 VLA 项目，与 LeRobot 项目分离
- `project/lerobot/`：所有 LeRobot 相关的内容都在这里
