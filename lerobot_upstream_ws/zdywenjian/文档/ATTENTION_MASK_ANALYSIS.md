# 注意力掩码尺寸不匹配根本原因分析

## 错误信息
```
RuntimeError: The size of tensor a (1068) must match the size of tensor b (1018) at non-singleton dimension 3
```
- 1068 - 1018 = 50 = `chunk_size`
- 发生在 `denoise_step` 的注意力计算中

## 代码流程分析

### 1. `denoise_step` 中的注意力掩码计算

```python
def denoise_step(self, prefix_pad_masks, past_key_values, x_t, timestep):
    suffix_embs, suffix_pad_masks, suffix_att_masks, adarms_cond = self.embed_suffix(x_t, timestep)
    
    suffix_len = suffix_pad_masks.shape[1]  # 应该是 chunk_size (50)
    batch_size = prefix_pad_masks.shape[0]
    prefix_len = prefix_pad_masks.shape[1]  # 图像emb + 语言token长度
    
    # 创建 prefix 的 2D 掩码: [batch, suffix_len, prefix_len]
    prefix_pad_2d_masks = prefix_pad_masks[:, None, :].expand(batch_size, suffix_len, prefix_len)
    
    # 创建 suffix 的 2D 掩码: [batch, suffix_len, suffix_len]
    suffix_att_2d_masks = make_att_2d_masks(suffix_pad_masks, suffix_att_masks)
    
    # 拼接: [batch, suffix_len, prefix_len + suffix_len]
    full_att_2d_masks = torch.cat([prefix_pad_2d_masks, suffix_att_2d_masks], dim=2)
    
    # 转换为 4D: [batch, 1, suffix_len, prefix_len + suffix_len]
    full_att_2d_masks_4d = self._prepare_attention_masks_4d(full_att_2d_masks)
    
    # 调用模型
    outputs_embeds, _ = self.paligemma_with_expert.forward(
        attention_mask=full_att_2d_masks_4d,
        ...
    )
```

### 2. `embed_suffix` 的实现

```python
def embed_suffix(self, noisy_actions, timestep):
    # noisy_actions: [batch, chunk_size, max_action_dim]
    # timestep: [batch]
    
    # 1. 嵌入时间步
    time_emb = create_sinusoidal_pos_embedding(...)  # [batch, action_in_proj.out_features]
    
    # 2. 投影动作
    action_emb = self.action_in_proj(noisy_actions)  # [batch, chunk_size, action_in_proj.out_features]
    
    # 3. 处理时间嵌入
    time_emb = self.time_mlp_in(time_emb)
    time_emb = F.silu(time_emb)
    time_emb = self.time_mlp_out(time_emb)
    time_emb = F.silu(time_emb)  # [batch, action_in_proj.out_features]
    
    # 4. 组合
    action_time_emb = action_emb  # [batch, chunk_size, action_in_proj.out_features]
    adarms_cond = time_emb  # [batch, action_in_proj.out_features]
    
    # 5. 创建掩码
    bsize, action_time_dim = action_time_emb.shape[:2]  # action_time_dim = chunk_size
    action_time_mask = torch.ones(bsize, action_time_dim, dtype=torch.bool, device=timestep.device)
    
    # 6. 注意力掩码
    att_masks += [1] + ([0] * (self.config.chunk_size - 1))
    
    return action_time_emb, action_time_mask, att_masks, adarms_cond
```

### 3. `make_att_2d_masks` 的实现

```python
def make_att_2d_masks(pad_masks, att_masks):
    # pad_masks: [batch, seq_len]
    # att_masks: [batch, seq_len]
    
    cumsum = torch.cumsum(att_masks, dim=1)  # [batch, seq_len]
    att_2d_masks = cumsum[:, None, :] <= cumsum[:, :, None]  # [batch, seq_len, seq_len]
    pad_2d_masks = pad_masks[:, None, :] * pad_masks[:, :, None]  # [batch, seq_len, seq_len]
    return att_2d_masks & pad_2d_masks  # [batch, seq_len, seq_len]
```

## 问题分析

### 关键发现

1. **`suffix_att_2d_masks` 的形状应该是 `[batch, suffix_len, suffix_len]`**
   - 其中 `suffix_len = chunk_size = 50`
   - `make_att_2d_masks` 返回 `[batch, seq_len, seq_len]`，其中 `seq_len = suffix_pad_masks.shape[1]`

2. **`prefix_pad_2d_masks` 的形状是 `[batch, suffix_len, prefix_len]`**
   - 通过 `expand` 创建，第二个维度是 `suffix_len`

3. **`full_att_2d_masks` 的形状应该是 `[batch, suffix_len, prefix_len + suffix_len]`**
   - 通过 `torch.cat([prefix_pad_2d_masks, suffix_att_2d_masks], dim=2)` 创建

### 可能的问题

#### 问题 A：`suffix_pad_masks.shape[1]` 不等于 `chunk_size`

如果 `action_time_emb` 的形状不是 `[batch, chunk_size, ...]`，那么：
- `suffix_pad_masks.shape[1]` 会不对
- `suffix_att_2d_masks` 的形状会不对
- 导致拼接时尺寸不匹配

**检查点**：
- `action_in_proj` 的输出维度
- `noisy_actions` 的 `chunk_size` 维度是否正确

#### 问题 B：模型内部使用了错误的序列长度

在 `paligemma_with_expert.forward` 中，模型可能：
- 使用了 `past_key_values` 中的序列长度
- 或者从 `inputs_embeds` 推断序列长度
- 如果推断错误，会导致注意力掩码尺寸不匹配

**检查点**：
- `past_key_values` 的序列长度
- `inputs_embeds` 的序列长度
- 模型内部对序列长度的处理

#### 问题 C：`prefix_len` 计算错误

如果 `prefix_pad_masks` 的长度计算错误（比如包含了额外的padding），会导致：
- `prefix_pad_2d_masks` 的第三个维度不对
- `full_att_2d_masks` 的第三个维度不对

**检查点**：
- `embed_prefix` 返回的 `prefix_pad_masks` 长度
- 图像嵌入的长度
- 语言token的长度

## 1068 vs 1018 的分析

- **1068**: 可能是 `prefix_len + suffix_len` 的实际值
- **1018**: 可能是模型内部期望的序列长度
- **差值 50**: 正好是 `chunk_size`

**假设**：
- 模型内部可能使用了 `prefix_len + chunk_size - 1` 或类似的错误计算
- 或者 `suffix_len` 被错误地计算为 `chunk_size - 1` 或 `chunk_size + 1`

## 建议的调试步骤

1. **打印 `denoise_step` 中的关键尺寸**：
   ```python
   print(f"prefix_len: {prefix_len}")
   print(f"suffix_len: {suffix_len}")
   print(f"prefix_pad_2d_masks.shape: {prefix_pad_2d_masks.shape}")
   print(f"suffix_att_2d_masks.shape: {suffix_att_2d_masks.shape}")
   print(f"full_att_2d_masks.shape: {full_att_2d_masks.shape}")
   ```

2. **检查 `embed_suffix` 的返回值**：
   ```python
   print(f"action_time_emb.shape: {action_time_emb.shape}")
   print(f"suffix_pad_masks.shape: {suffix_pad_masks.shape}")
   ```

3. **检查 `embed_prefix` 的返回值**：
   ```python
   print(f"prefix_embs.shape: {prefix_embs.shape}")
   print(f"prefix_pad_masks.shape: {prefix_pad_masks.shape}")
   ```

4. **检查模型内部的序列长度**：
   - 在 `paligemma_with_expert.forward` 中打印 `inputs_embeds` 的序列长度
   - 检查 `past_key_values` 的序列长度

## 最可能的原因

基于错误信息（1068 vs 1018，差值50），最可能的原因是：

**`suffix_len` 被错误地计算或使用了错误的值**，导致：
- `suffix_att_2d_masks` 的形状是 `[batch, 1018, 1018]` 而不是 `[batch, 50, 50]`
- 或者 `prefix_pad_2d_masks` 的第二个维度是 1018 而不是 50

这可能是因为：
1. `action_time_emb` 的形状不对
2. `suffix_pad_masks` 的长度不对
3. 模型权重不匹配导致某些层的输出尺寸不对
