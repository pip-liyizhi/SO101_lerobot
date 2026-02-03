# Paligemma Tokenizer 下载步骤

## 问题说明

`google/paligemma-3b-pt-224` 是一个 **Gated Model（受限模型）**，需要：
1. ✅ 登录 Hugging Face 账号
2. ✅ 同意 Google 的使用许可

**这不是网络问题，而是访问权限问题！**

## 解决步骤

### 步骤 1：登录 Hugging Face

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
huggingface-cli login
```

按提示输入你的 Hugging Face Access Token（如果没有，去 https://huggingface.co/settings/tokens 创建）

### 步骤 2：同意模型许可

**重要**：即使已登录，也需要在网页上同意许可：

1. 访问：https://huggingface.co/google/paligemma-3b-pt-224
2. 如果看到 "Access PaliGemma on Hugging Face" 按钮，点击它
3. 阅读并同意 Google 的使用许可
4. 点击 "Agree and access repository"

### 步骤 3：下载 Tokenizer

运行下载脚本：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
chmod +x zdywenjian/scripts/download_tokenizer_with_login.sh
./zdywenjian/scripts/download_tokenizer_with_login.sh
```

或者手动运行：

```bash
source venv_gpu/bin/activate
python3 << 'PYTHON'
from huggingface_hub import snapshot_download
import os

cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
os.makedirs(cache_dir, exist_ok=True)

print("正在下载 google/paligemma-3b-pt-224 tokenizer...")
snapshot_download(
    repo_id="google/paligemma-3b-pt-224",
    cache_dir=cache_dir,
    local_files_only=False,
    allow_patterns=["tokenizer*", "*.json", "*.txt", "*.model"]
)
print("✓ Tokenizer 下载完成！")
PYTHON
```

### 步骤 4：验证

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate
python3 zdywenjian/scripts/check_tokenizer.py
```

## 如果仍然失败

### 选项 A：使用镜像站点

```bash
export HF_ENDPOINT=https://hf-mirror.com
./zdywenjian/scripts/download_tokenizer_with_login.sh
```

### 选项 B：手动下载（如果网页可以访问）

1. 登录并同意许可后，访问：https://huggingface.co/google/paligemma-3b-pt-224/tree/main
2. 下载以下文件：
   - `tokenizer_config.json`
   - `tokenizer.json`
   - `tokenizer.model`
   - `special_tokens_map.json`
   - `added_tokens.json`
3. 创建目录并复制文件：

```bash
mkdir -p ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/snapshots/main
# 将下载的文件复制到上述目录
cd ~/.cache/huggingface/hub/models--google--paligemma-3b-pt-224/
ln -s snapshots/main latest
```

## 常见错误

### 错误 1：`OSError: You are trying to access a gated repo`

**解决**：需要先同意许可（步骤 2）

### 错误 2：`SSLError` 或网络错误

**解决**：
- 尝试使用镜像：`export HF_ENDPOINT=https://hf-mirror.com`
- 或配置代理（如果有）

### 错误 3：`401 Unauthorized`

**解决**：重新登录 `huggingface-cli login`

## 验证成功标志

运行 `python3 zdywenjian/scripts/check_tokenizer.py` 应该看到：

```
✓ Tokenizer 目录存在
  ✓ tokenizer_config.json
  ✓ tokenizer.json
✓ Tokenizer 加载成功！
  词汇表大小: [数字]
```
