# 文档索引

## 📁 目录结构

```
project/
├── 自定义文件/
│   └── 文档/
│       ├── my_docs/          # 我生成的文档
│       └── project_root_docs/ # 项目根目录的文档
└── my_scripts/                # 我生成的脚本（项目根目录下，避免中文路径）
```

## 📄 我生成的文档（my_docs/）

### 环境配置相关
- `ENVIRONMENT_SETUP.md` - 环境配置指南
- `INSTALL_GUIDE.md` - 安装指南
- `QUICKSTART.md` - 快速开始指南
- `QUICK_REFERENCE.md` - 快速参考手册
- `PROJECT_STRUCTURE.md` - 项目结构说明
- `README.md` - 项目主文档

### Pi 0.5 相关
- `PI05_QUICKSTART.md` - Pi 0.5 快速开始
- `PI05_DEPLOYMENT.md` - Pi 0.5 部署指南

### SO101 相关文档
- `SO101_*.md` - SO101 平台相关的所有文档

### 其他文档
- `INSTALL_OPENCV_GUI.md` - OpenCV GUI 安装指南
- `MANUAL_DOWNLOAD.md` - 手动下载模型指南
- `TEST_*.md` - 测试相关文档
- `README_TEST.md` - 测试说明
- `INFERENCE_STATUS.md` - 推理状态

## 🔧 我生成的脚本（my_scripts/）

**位置**：`/home/leaprobotics002/project/my_scripts/`（项目根目录下）

### CH340 驱动相关
- `quick_setup.sh` - CH340 快速配置脚本
- `一键配置.sh` - CH340 一键配置脚本
- `check_ch340.sh` - CH340 驱动检查脚本
- `install_ch340_driver.sh` - CH340 驱动安装脚本

### SO101 相关
- `so101_commands.sh` - SO101 快速命令脚本

### 摄像头相关
- `show_camera.py` - 显示摄像头画面
- `show_leader_joints.py` - 显示主臂关节角度

### SO101 遥操作相关
- `teleoperate_*.py` - 各种遥操作脚本
- `simple_teleoperate.py` - 简化遥操作
- `start_teleoperation.py` - 启动遥操作

### 诊断和检查
- `check_*.py` - 各种检查脚本
- `diagnose_*.py` - 诊断脚本
- `find_*.py` - 查找脚本
- `test_*.py` - 测试脚本

### 其他工具
- `setup_*.py` - 设置脚本
- `fix_*.sh` - 修复脚本
- `quick_*.sh` - 快速脚本

## 📝 使用说明

所有脚本都需要在**项目根目录**运行：

```bash
# 进入项目根目录
cd /home/leaprobotics002/project

# 激活虚拟环境
source lerobot/venv/bin/activate

# 运行脚本（示例）
python my_scripts/show_camera.py --list
python my_scripts/show_leader_joints.py --port /dev/ttyACM1
python my_scripts/teleoperate_joint2_fix.py --follower-port /dev/ttyACM0 --leader-port /dev/ttyACM1
```

## ⚠️ 重要提示

- **原始文件**：LeRobot 的原始文件已恢复到 `lerobot/` 目录
- **我的文档**：我生成的文档在 `自定义文件/文档/my_docs/` 目录下
- **我的脚本**：我生成的脚本在 `my_scripts/` 目录下（项目根目录，避免中文路径）
- **脚本路径**：所有文档中的路径引用已更新为 `my_scripts/`
