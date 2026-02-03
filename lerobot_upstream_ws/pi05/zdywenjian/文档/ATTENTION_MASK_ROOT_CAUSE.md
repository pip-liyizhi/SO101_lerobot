# 注意力掩码尺寸不匹配根本原因分析

## 错误信息
```
RuntimeError: The size of tensor a (1068) must match the size of tensor b (1018) at non-singleton dimension 3
```
- **1068 - 1018 = 50 = `chunk_size`**
- 发生在 `denoise_step` → `paligemma_with_expert.forward` 的注意力计算中

## 根本原因分析

### 关键发现

从代码分析，`denoise_step` 中的注意力掩码计算流程：

```python
# 1. embed_suffix 返回
suffix_embs, suffix_pad_masks, suffix_att_masks, adarms_cond = self.embed_suffix(x_t, timestep)
# suffix_pad_masks.shape = [batch, action_time_dim]
# 其中 action_time_dim 应该是 chunk_size (50)

# 2. 计算尺寸
suffix_len = suffix_pad_masks.shape[1]  # 应该是 50
prefix_len = prefix_pad_masks.shape[1]  # 图像emb + 语言token长度

# 3. 创建注意力掩码
prefix_pad_2d_masks = prefix_pad_masks[:, None, :].expand(batch_size, suffix_len, prefix_len)
# 形状: [batch, suffix_len, prefix_len]

suffix_att_2d_masks = make_att_2d_masks(suffix_pad_masks, suffix_att_masks)
# 形状: [batch, suffix_len, suffix_len]

full_att_2d_masks = torch.cat([prefix_pad_2d_masks, suffix_att_2d_masks], dim=2)
# 形状: [batch, suffix_len, prefix_len + suffix_len]
```

### 问题定位

**最可能的原因**：`suffix_pad_masks.shape[1]` 不等于 `chunk_size` (50)，而是等于 `prefix_len` 或其他值。

**证据**：
- 错误信息：1068 vs 1018，差值50
- 如果 `suffix_len = prefix_len = 1018`，那么：
  - `full_att_2d_masks.shape = [batch, 1018, 1018 + 1018] = [batch, 1018, 2036]`
  - 但模型期望 `[batch, 50, prefix_len + 50] = [batch, 50, 1068]`
  - 这会导致尺寸不匹配

**或者**：
- 如果 `suffix_len = 50`，`prefix_len = 1018`，那么：
  - `full_att_2d_masks.shape = [batch, 50, 1018 + 50] = [batch, 50, 1068]`
  - 但模型内部使用了 `prefix_len = 1018` 而不是 `prefix_len + suffix_len = 1068`
  - 这也会导致尺寸不匹配

### 可能的原因

#### 原因 1：`embed_suffix` 返回的 `suffix_pad_masks` 长度不对

**检查点**：
```python
# 在 embed_suffix 中
action_emb = self.action_in_proj(noisy_actions)  # [batch, chunk_size, ...]
action_time_emb = action_emb  # [batch, chunk_size, ...]
bsize, action_time_dim = action_time_emb.shape[:2]  # action_time_dim 应该是 chunk_size
action_time_mask = torch.ones(bsize, action_time_dim, ...)  # [batch, chunk_size]
```

**如果 `action_time_dim != chunk_size`**，说明：
- `noisy_actions` 的 `chunk_size` 维度不对
- 或者 `action_in_proj` 的输出维度不对

#### 原因 2：模型权重不匹配导致维度错误

**检查点**：
- `action_in_proj` 的权重是否正确加载
- `action_in_proj.out_features` 是否正确
- `noisy_actions` 的输入维度是否正确

#### 原因 3：`past_key_values` 中的序列长度不匹配

**检查点**：
- `past_key_values` 来自 `sample_actions` 中的 `prefix forward`
- 如果 `prefix_len` 计算错误，`past_key_values` 的序列长度也会不对
- 在 `denoise_step` 中使用 `past_key_values` 时，可能导致尺寸不匹配

## 解决方案

### 方案 1：添加调试信息（推荐）

在 `denoise_step` 中添加打印语句：

```python
def denoise_step(self, prefix_pad_masks, past_key_values, x_t, timestep):
    suffix_embs, suffix_pad_masks, suffix_att_masks, adarms_cond = self.embed_suffix(x_t, timestep)
    
    suffix_len = suffix_pad_masks.shape[1]
    batch_size = prefix_pad_masks.shape[0]
    prefix_len = prefix_pad_masks.shape[1]
    
    # 添加调试信息
    print(f"[DEBUG] prefix_len: {prefix_len}")
    print(f"[DEBUG] suffix_len: {suffix_len} (应该是 {self.config.chunk_size})")
    print(f"[DEBUG] suffix_pad_masks.shape: {suffix_pad_masks.shape}")
    print(f"[DEBUG] x_t.shape: {x_t.shape}")
    
    # ... 后续代码
```

### 方案 2：检查 `embed_suffix` 的输入

确保 `x_t` (noisy_actions) 的形状正确：

```python
# 在 sample_actions 中
actions_shape = (
    bsize,
    self.config.chunk_size,  # 必须是 chunk_size
    self.config.max_action_dim,
)
noise = self.sample_noise(actions_shape, device)
```

### 方案 3：检查模型权重

确保 `action_in_proj` 的权重正确加载，特别是：
- `action_in_proj.weight.shape` 应该是 `[action_expert_config.width, max_action_dim]`
- `action_in_proj.out_features` 应该是 `action_expert_config.width`

## 下一步行动

1. **在 `denoise_step` 中添加调试信息**，打印关键尺寸
2. **检查 `embed_suffix` 的输入和输出**，确认 `suffix_pad_masks.shape[1]` 是否等于 `chunk_size`
3. **检查 `past_key_values` 的序列长度**，确认是否与 `prefix_len` 匹配
4. **如果问题持续**，考虑检查模型权重是否正确加载

## 最可能的原因（总结）

**`suffix_pad_masks.shape[1]` 不等于 `chunk_size` (50)，而是等于 `prefix_len` (1018) 或其他值**。

这导致：
- `suffix_att_2d_masks` 的形状是 `[batch, 1018, 1018]` 而不是 `[batch, 50, 50]`
- `full_att_2d_masks` 的形状是 `[batch, 1018, 2036]` 而不是 `[batch, 50, 1068]`
- 模型内部期望 `[batch, 50, 1068]`，但实际得到 `[batch, 1018, 2036]`，导致尺寸不匹配

**根本原因**：可能是 `noisy_actions` 的 `chunk_size` 维度不对，或者 `action_in_proj` 的输出维度不对。
