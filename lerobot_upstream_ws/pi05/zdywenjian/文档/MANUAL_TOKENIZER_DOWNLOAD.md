# 手动下载 Paligemma Tokenizer 指南

由于网络环境限制，无法自动下载 tokenizer。请按照以下步骤手动下载：

## 方法 1：使用浏览器下载（推荐）

### 步骤 1：访问 Hugging Face 页面

在**有网络的环境**（可以是其他电脑）访问：
```
https://huggingface.co/google/paligemma-3b-pt-224/tree/main
```

### 步骤 2：下载必需文件

下载以下文件（点击文件名，然后点击下载按钮）：

1. `tokenizer_config.json`
2. `tokenizer.json`
3. `vocab.txt`（如果有）
4. `merges.txt`（如果有）
5. `special_tokens_map.json`
6. `added_tokens.json`（如果有）

### 步骤 3：创建缓存目录结构

在当前机器上运行：

```bash
mkdir -p ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main
```

### 步骤 4：复制文件到缓存目录

将下载的文件复制到：
```
~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main/
```

### 步骤 5：创建符号链接（LeRobot 需要）

```bash
cd ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/
ln -s snapshots/main latest
```

## 方法 2：使用 wget/curl（如果有命令行访问）

```bash
# 创建目录
mkdir -p ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main
cd ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main

# 下载文件（替换 URL 为实际可访问的地址）
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/tokenizer_config.json
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/tokenizer.json
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/vocab.txt
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/merges.txt
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/special_tokens_map.json
wget https://huggingface.co/google/paligemma-3b-pt-224/resolve/main/added_tokens.json

# 创建符号链接
cd ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/
ln -s snapshots/main latest
```

## 方法 3：从其他已下载的机器复制

如果其他机器已经下载过，可以直接复制整个缓存目录：

```bash
# 在已下载的机器上打包
tar -czf paligemma_cache.tar.gz ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224

# 复制到当前机器后解压
tar -xzf paligemma_cache.tar.gz -C ~/.cache/huggingface/hub/
```

## 验证下载

下载完成后，运行以下命令验证：

```bash
source venv_gpu/bin/activate
python3 << 'PYTHON'
from transformers import AutoTokenizer
import os

tokenizer_path = os.path.expanduser("~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main")
if os.path.exists(tokenizer_path):
    try:
        tokenizer = AutoTokenizer.from_pretrained(tokenizer_path, local_files_only=True)
        print("✓ Tokenizer 加载成功！")
        print(f"词汇表大小: {len(tokenizer)}")
    except Exception as e:
        print(f"✗ Tokenizer 加载失败: {e}")
else:
    print(f"✗ 目录不存在: {tokenizer_path}")
PYTHON
```

## 最小必需文件列表

如果空间有限，至少需要以下文件：
- `tokenizer_config.json`（必需）
- `tokenizer.json`（必需）
- `special_tokens_map.json`（推荐）

## 注意事项

1. 确保文件权限正确（可读）
2. 确保目录结构完整
3. 如果使用符号链接，确保链接正确
