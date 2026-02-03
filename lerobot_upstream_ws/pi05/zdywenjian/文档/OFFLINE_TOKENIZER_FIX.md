# Pi0.5 离线 Tokenizer 问题解决方案

## 问题描述

运行 Pi0.5 推理时，出现网络连接错误：
```
OSError: We couldn't connect to 'https://huggingface.co' to load the files, 
and couldn't find them in the cached files.
```

**根本原因**：Pi0.5 需要 `google/paligemma-3b-pt-224` tokenizer，但：
1. 本地缓存中没有该 tokenizer
2. 网络不可达，无法从 Hugging Face 下载

## 解决方案

### 方案 1：在有网络的环境下载 Tokenizer（推荐）

**步骤 1**：在有网络的环境运行以下命令：

```bash
# 激活虚拟环境
source /home/leaprobotics002/project/lerobot_upstream_ws/venv_gpu/bin/activate

# 下载 tokenizer
python3 << 'PYTHON'
from huggingface_hub import snapshot_download
import os

cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
os.makedirs(cache_dir, exist_ok=True)

print("正在下载 google/paligemma-3b-pt-224 tokenizer...")
try:
    snapshot_download(
        repo_id="google/paligemma-3b-pt-224",
        cache_dir=cache_dir,
        local_files_only=False,
        allow_patterns=["tokenizer*", "*.json", "*.txt"]
    )
    print("✓ Tokenizer 下载完成！")
    print(f"缓存位置: {cache_dir}/models--google--paligemma-3b-pt-224")
except Exception as e:
    print(f"✗ 下载失败: {e}")
PYTHON
```

**步骤 2**：如果是在其他机器下载，需要将缓存目录复制到当前机器：

```bash
# 在其他机器上打包
tar -czf paligemma_tokenizer_cache.tar.gz ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224

# 复制到当前机器后解压
tar -xzf paligemma_tokenizer_cache.tar.gz -C ~/.cache/huggingface/hub/
```

**步骤 3**：验证 tokenizer 是否已下载：

```bash
ls -la ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/
```

### 方案 2：配置代理或 VPN

如果网络环境有代理或 VPN，可以配置：

```bash
export HTTP_PROXY=http://your-proxy:port
export HTTPS_PROXY=http://your-proxy:port
```

### 方案 3：使用镜像站点

如果在中国大陆，可以使用 Hugging Face 镜像：

```bash
export HF_ENDPOINT=https://hf-mirror.com
```

## 已完成的代码修改

我已经修改了 `tokenizer_processor.py`，使其优先使用本地缓存：

- 文件位置：`venv_gpu/lib/python3.12/site-packages/lerobot/processor/tokenizer_processor.py`
- 修改内容：添加了 `local_files_only=True` 优先尝试，如果失败再尝试联网

## 验证步骤

下载 tokenizer 后，运行以下命令验证：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python3 << 'PYTHON'
from transformers import AutoTokenizer
try:
    tokenizer = AutoTokenizer.from_pretrained("google/paligemma-3b-pt-224", local_files_only=True)
    print("✓ Tokenizer 加载成功！")
except Exception as e:
    print(f"✗ Tokenizer 加载失败: {e}")
PYTHON
```

## 下一步

完成 tokenizer 下载后，重新运行部署命令：

```bash
python my_scripts/deploy_pi05_with_camera.py \
    --robot_port /dev/ttyACM0 \
    --robot_id my_so101_follower \
    --camera_index 0 \
    --task_description "Pick up the block" \
    --device cuda \
    --frequency 10.0
```
