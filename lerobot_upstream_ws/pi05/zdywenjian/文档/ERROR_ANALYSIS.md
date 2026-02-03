# 错误分析：注意力掩码尺寸不匹配

## 错误信息

```
RuntimeError: The size of tensor a (1068) must match the size of tensor b (1018) at non-singleton dimension 3
```

发生在：`gemma_expert.model.forward` 的注意力计算中

## 分析

### 1. 错误位置
- 文件：`modeling_pi05.py` 第 866 行
- 函数：`denoise_step` → `paligemma_with_expert.forward`
- 错误发生在注意力掩码计算时

### 2. 尺寸差异
- 1068 - 1018 = 50
- 50 正好等于 `chunk_size: 50`
- 说明可能是 prefix 或 suffix 的长度计算有问题

### 3. 可能原因

#### 原因 A：模型权重不匹配（最可能）
从日志看，模型加载时有很多 missing/unexpected keys：
- Missing keys: 主要是 `layernorm.weight` 相关
- Unexpected keys: 主要是 `layernorm.dense.*` 相关

这可能导致模型某些层的输出尺寸不对，进而影响注意力掩码的计算。

#### 原因 B：黑屏摄像头处理器问题（不太可能）
- 从日志看，模型已识别三个摄像头输入
- 说明黑屏摄像头处理器可能已经工作
- 但如果添加的图像格式不对，可能导致问题

#### 原因 C：任务描述 tokenize 问题（不太可能）
- 任务描述 "Pick up the block" 很短
- tokenizer_max_length=200，应该足够

### 4. 源代码分析

从 `modeling_pi05.py` 看：
- `embed_prefix` 处理图像和语言token（第 610-651 行）
- `embed_suffix` 处理动作序列（第 653-698 行）
- `denoise_step` 组合 prefix 和 suffix（第 842-878 行）

错误发生在 `denoise_step` 中，说明 prefix 或 suffix 的长度计算有问题。

### 5. 建议

**优先检查模型权重不匹配问题**：
1. 检查模型权重是否完整
2. 检查是否有其他版本的模型权重可用
3. 检查模型配置是否与权重匹配

**其次检查黑屏摄像头处理器**：
1. 确认黑屏摄像头处理器是否正确添加图像
2. 确认添加的图像格式是否正确（numpy array, uint8, (H, W, 3)）
3. 确认图像是否在正确的时机添加（在观察处理管道中）

## 我的判断

**最可能的原因**：模型权重不匹配，导致某些层的输出尺寸不对。

**黑屏摄像头处理器**：可能已经正常工作（从日志看模型已识别三个摄像头），但需要确认。

**建议**：先检查模型权重问题，如果权重确实不匹配，可能需要：
1. 使用正确版本的模型权重
2. 或者接受权重不匹配的警告，看看是否能继续运行（某些 missing keys 可能不影响推理）
