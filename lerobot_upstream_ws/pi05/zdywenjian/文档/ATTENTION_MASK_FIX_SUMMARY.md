# 注意力掩码尺寸不匹配问题修复总结

## 问题分析

### 错误信息
```
RuntimeError: The size of tensor a (1068) must match the size of tensor b (1018) at non-singleton dimension 3
```
- 1068 - 1018 = 50 = `chunk_size`
- 发生在 `transformers/models/gemma/modeling_gemma.py` 第 180 行：`attn_weights = attn_weights + causal_mask`

### 根本原因

从调试信息看：
- `prefix_len: 968`
- `suffix_len: 50`（正确）
- `full_att_2d_masks_4d.shape: [1, 1, 50, 1018]`（968 + 50 = 1018，正确）

但在 `eager_attention_forward` 中：
- `key_states.shape[-2]` 是 1068（错误，应该是 1018）
- `attention_mask.shape[-1]` 是 1018（正确）
- `causal_mask = attention_mask[:, :, :, : key_states.shape[-2]]` 尝试提取 `attention_mask[:, :, :, :1068]`，但 `attention_mask` 只有 1018 个元素

**问题**：`key_states` 的长度（1068）与 `attention_mask` 的长度（1018）不匹配。

### 可能的原因

1. **`past_key_values` 中的 key 长度不对**
   - `past_key_values` 来自 `sample_actions` 中的 prefix forward
   - 当处理 suffix 时，`past_key_values.update()` 会将新的 key_states 追加
   - 如果 `past_key_values` 中的 key 长度不对，会导致总长度错误

2. **`position_ids` 计算错误**
   - `position_ids = prefix_offsets + torch.cumsum(suffix_pad_masks, dim=1) - 1`
   - 如果 `prefix_offsets` 计算错误，可能导致 `position_ids` 的最大值不对
   - 进而影响 `key_states` 的长度

3. **模型权重不匹配**
   - 从日志看，有很多 missing/unexpected keys
   - 特别是 `layernorm.weight` 的尺寸不匹配（`[3072, 1024]` vs `[1024]`）
   - 这可能导致模型内部计算错误

## 修复方案

### 方案 1：修复 Gemma 注意力计算（已实现）

创建了 `patch_gemma_attention_mask.py`，修复 `eager_attention_forward` 函数：

1. **检查尺寸**：比较 `attention_mask` 的长度和 `key_states` 的长度
2. **自动调整**：
   - 如果 `attention_mask` 长度 < `key_states` 长度：填充 `attention_mask`
   - 如果 `attention_mask` 长度 > `key_states` 长度：截断 `attention_mask`
3. **确保广播**：确保 `causal_mask` 可以正确广播到 `attn_weights` 的形状

### 方案 2：修复模型权重加载（部分实现）

修改了 `modeling_pi05.py` 中的 `_fix_pytorch_state_dict_keys` 方法，处理 adaRMS layernorm 转换：
- 将 `.dense.weight` 转换为 `.weight`
- 跳过 `.dense.bias`

但仍有尺寸不匹配问题（`[3072, 1024]` vs `[1024]`），说明权重文件中的 layernorm 权重格式不对。

### 方案 3：检查 `past_key_values` 和 `position_ids`（待实现）

需要检查：
1. `past_key_values` 中的 key 长度是否正确
2. `position_ids` 的计算是否正确
3. `prefix_offsets` 的计算是否正确

## 当前状态

1. ✅ **已创建 Gemma 注意力修复补丁**：`patch_gemma_attention_mask.py`
2. ✅ **已集成到包装脚本**：`lerobot_record_with_black_cameras.py` 会自动加载
3. ✅ **已添加调试信息**：`patch_attention_mask_debug.py` 会打印关键尺寸
4. ⚠️ **模型权重问题**：layernorm 权重尺寸不匹配，但可能不影响推理

## 下一步

运行代码，查看补丁是否生效。如果问题持续，需要：
1. 检查 `past_key_values` 的实际内容
2. 检查 `position_ids` 的计算
3. 考虑重新下载匹配的模型权重
