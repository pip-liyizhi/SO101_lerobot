# Pi 0.5 模型手动下载指南

## 📥 模型下载链接

### 主模型页面
**Hugging Face 模型页面**: https://huggingface.co/lerobot/pi05_base

### 直接下载链接

模型文件通常包括以下文件，你可以从 Hugging Face 页面下载：

1. **配置文件**
   - `config.json` - 模型配置
   - `preprocessor_config.json` - 预处理器配置
   - `tokenizer_config.json` - 分词器配置

2. **模型权重文件**（通常很大，几个 GB）
   - `model.safetensors` 或 `pytorch_model.bin` - 模型权重
   - 可能还有分片的文件如 `model-00001-of-00002.safetensors`

3. **分词器文件**
   - `tokenizer.json`
   - `vocab.json`
   - `merges.txt`

4. **其他文件**
   - `README.md`
   - `.gitattributes`

## 📂 下载后放置位置

下载后，将文件放置到 Hugging Face 缓存目录：

```bash
~/.cache/huggingface/hub/models--lerobot--pi05_base/
```

具体结构应该是：
```
~/.cache/huggingface/hub/
└── models--lerobot--pi05_base/
    └── snapshots/
        └── [commit_hash]/
            ├── config.json
            ├── model.safetensors
            ├── preprocessor_config.json
            ├── tokenizer.json
            └── ... (其他文件)
```

## 🔧 手动下载步骤

### 方法 1: 使用 huggingface-cli（推荐）

如果网络恢复后：

```bash
# 登录（如果需要）
huggingface-cli login

# 下载整个模型仓库
huggingface-cli download lerobot/pi05_base --local-dir ~/.cache/huggingface/hub/models--lerobot--pi05_base/snapshots/main
```

### 方法 2: 使用 Python 脚本下载

```python
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="lerobot/pi05_base",
    local_dir="~/.cache/huggingface/hub/models--lerobot--pi05_base/snapshots/main",
    local_dir_use_symlinks=False
)
```

### 方法 3: 从网页手动下载

1. 访问：https://huggingface.co/lerobot/pi05_base/tree/main
2. 点击每个文件右侧的下载按钮
3. 下载所有文件到本地
4. 按照上面的目录结构放置

## 📋 必需文件清单

最小必需文件：
- ✅ `config.json` - **必需**
- ✅ `model.safetensors` 或 `pytorch_model.bin` - **必需**
- ✅ `preprocessor_config.json` - **必需**
- ✅ `tokenizer.json` - **必需**（如果使用语言指令）

## ✅ 验证模型完整性

下载完成后，运行验证脚本：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/check_pi05_model.py
```

## 🔗 相关模型链接

- **基础模型**: https://huggingface.co/lerobot/pi05_base
- **Libero 微调模型**: https://huggingface.co/lerobot/pi05_libero

## 💡 提示

1. **文件大小**: 模型文件可能很大（几 GB），确保有足够的磁盘空间
2. **下载速度**: 如果下载慢，可以尝试使用镜像站点
3. **完整性**: 下载后务必验证文件完整性

## 🚀 下载完成后

一旦文件放置正确，运行：

```bash
cd lerobot
source venv/bin/activate
python my_scripts/test_pi05_inference.py
```

模型会自动从缓存目录加载！
