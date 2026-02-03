# past_key_values 累积问题修复

## 问题根源

根据网上搜索结果和源代码分析，问题在于：

**即使 `use_cache=False`，`past_key_values.update()` 仍会被调用，导致缓存累积。**

在 `sample_actions` 的循环中：
1. `denoise_step` 会被调用多次（`num_inference_steps=10` 次）
2. 每次调用时，`past_key_values.update()` 都会将新的 key/value 追加到缓存中
3. 导致 `past_key_values` 的长度不断增加：
   - 第1次：968 (prefix) + 50 (suffix) = 1018
   - 第2次：1018 + 50 = 1068
   - 第3次：1068 + 50 = 1118
   - ...

但 `attention_mask` 的长度始终是 1018（prefix_len + suffix_len），导致尺寸不匹配。

## 修复方案

在 `sample_actions` 中：
1. **保存初始 `past_key_values` 的深拷贝**（只包含 prefix 的 key/value）
2. **在每次 `denoise_step` 调用前，重置 `past_key_values` 到初始状态**

这样可以确保每次 `denoise_step` 调用时，`past_key_values` 都只包含 prefix 的 key/value，不会累积。

## 实现

已创建 `patch_sample_actions` 函数，通过猴子补丁修复：
- 保存初始 `past_key_values` 的深拷贝
- 在循环中，每次 `denoise_step` 调用前，创建新的 `past_key_values`（从初始状态复制）

## 参考资料

- [GitHub Issue: Do not update cache when use_cache=False](https://github.com/huggingface/transformers/issues/37078)
- [GitHub Issue: Cache updating when use_cache = False](https://github.com/huggingface/transformers/issues/32843)

这是 transformers 库的已知问题，我们的修复方案是合理的。
