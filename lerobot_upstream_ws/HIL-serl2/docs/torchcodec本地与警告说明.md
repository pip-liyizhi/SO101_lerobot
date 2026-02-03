# TorchCodec 本地目录与警告说明

## 一、你看到的警告

运行 lerobot 训练或加载数据集时可能出现：

```text
'torchcodec' is not available in your platform, falling back to 'pyav' as a default decoder
```

- **含义**：lerobot 优先用 `torchcodec` 解码视频；未安装时自动改用 **pyav**。
- **影响**：**无**。pyav 已足够，训练与数据加载正常，可不处理。

---

## 二、你下载的目录

你把 **torchcodec 源码** 放到了：

- `HIL-serl2/torchcodec-main`（即项目里的 `torchcodec-main`）

这是 **源码仓库**，不是已安装的包。要“用上” torchcodec 有两种方式。

---

## 三、两种使用方式

### 方式 1：安装预编译包（推荐，需联网一次）

直接装 PyPI 上的 wheel，无需本地源码：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
pip install torchcodec
```

若本机有 CUDA，可按 [官方说明](https://github.com/pytorch/torchcodec#installing-cuda-enabled-torchcodec) 指定 CUDA 版本，例如：

```bash
pip install torchcodec --index-url=https://download.pytorch.org/whl/cu126
```

装好后，lerobot 会优先用 torchcodec，上述警告会消失。

**预编译包下载入口：**

- PyPI：<https://pypi.org/project/torchcodec/#files>  
  在页面里选对应 Python 版本和系统（如 `manylinux`、`cp312` 等）的 `.whl` 下载，然后：

  ```bash
  pip install /path/to/downloaded.whl
  ```

---

### 方式 2：用本地源码编译安装（高级）

你已有 `HIL-serl2/torchcodec-main`，若希望从本地安装：

1. 依赖：当前 venv 里已安装的 PyTorch、系统 FFmpeg（含开发库，如 `libavcodec-dev` 等）、CMake、C++ 编译器等。
2. 在工程根目录下：

   ```bash
   source venv_gpu/bin/activate
   cd /home/leaprobotics002/project/lerobot_upstream_ws/HIL-serl2/torchcodec-main
   pip install -e . --no-build-isolation
   ```

编译若报错，多半是缺 FFmpeg 开发库或 CMake，需按报错装齐后再执行上述命令。

---

## 四、小结

| 情况 | 建议 |
|------|------|
| 不想折腾、训练/数据已正常 | **忽略警告**，继续用 pyav 即可。 |
| 想去掉警告、能联网 | `pip install torchcodec` 或从 PyPI 下载对应 `.whl` 安装。 |
| 已下载 `torchcodec-main` 且想从本地装 | 按“方式 2”在 `torchcodec-main` 下执行 `pip install -e . --no-build-isolation`（需满足编译依赖）。 |

当前 **前置训练、奖励模型训练** 不依赖 torchcodec，用 pyav 即可完成。
