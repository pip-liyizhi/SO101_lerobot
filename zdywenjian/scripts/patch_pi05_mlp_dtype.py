"""
[CRITICAL FIX V2] 深度修复 Pi0.5 (Gemma) 的类型安全问题。

修复目标：
1. GemmaDecoderLayer: 确保进入 MLP 的数据是 float。
2. GemmaMLP (新增): 确保 Linear4bit (gate_proj/up_proj) 的输出是 float。
   解决 'GeluCUDAKernelImpl not implemented for Byte' 问题。
3. PI05Policy.sample_actions: 强制使用 eager attention（避免 Flash Attention 版本不兼容）。

使用方法：
    from patch_pi05_mlp_dtype import patch_mlp_dtype_safety
    model = patch_mlp_dtype_safety(model)
"""

import torch
import torch.nn as nn
from transformers.models.gemma.modeling_gemma import GemmaDecoderLayer, GemmaMLP, GemmaAttention
from transformers.models.gemma.modeling_gemma import eager_attention_forward as original_eager_attention_forward
from typing import Optional, Tuple


def patch_mlp_dtype_safety(model=None):
    """
    [CRITICAL FIX V2] 深度修复 Pi0.5 (Gemma) 的类型安全问题。
    
    修复目标：
    1. GemmaDecoderLayer: 确保进入 MLP 的数据是 float。
    2. GemmaMLP (新增): 确保 Linear4bit (gate_proj/up_proj) 的输出是 float。
       解决 'GeluCUDAKernelImpl not implemented for Byte' 问题。
    
    参数 model 可以为 None，因为补丁直接修改类。
    """
    
    # 检查是否已经应用过补丁（避免重复应用）
    if hasattr(GemmaDecoderLayer, '_mlp_dtype_patch_applied'):
        print("[Patch] MLP dtype safety patch already applied to GemmaDecoderLayer and GemmaMLP")
        return model
    
    # =================================================================
    # 1. 修复 GemmaDecoderLayer (MLP 入口防御)
    # =================================================================
    def robust_decoder_layer_forward(
        self,
        hidden_states: torch.Tensor,
        attention_mask: Optional[torch.Tensor] = None,
        position_ids: Optional[torch.LongTensor] = None,
        past_key_value: Optional[Tuple[torch.Tensor]] = None,
        output_attentions: Optional[bool] = False,
        use_cache: Optional[bool] = False,
        cache_position: Optional[torch.LongTensor] = None,
        position_embeddings: Optional[Tuple[torch.Tensor, torch.Tensor]] = None,  # 添加 position_embeddings 参数
        **kwargs,
    ) -> Tuple[torch.FloatTensor, Optional[Tuple[torch.FloatTensor, torch.FloatTensor]]]:
        
        residual = hidden_states
        hidden_states = self.input_layernorm(hidden_states)
        
        # [PATCH] 确保 hidden_states 是 bfloat16（匹配量化权重的 dtype）
        # 检查权重 dtype（通常 q_proj 的权重 dtype 就是目标 dtype）
        if hasattr(self.self_attn, 'q_proj') and hasattr(self.self_attn.q_proj, 'weight'):
            target_dtype = self.self_attn.q_proj.weight.dtype
            if hidden_states.dtype != target_dtype:
                hidden_states = hidden_states.to(dtype=target_dtype)
        elif hidden_states.dtype != torch.bfloat16:
            # 默认使用 bfloat16（量化模型通常使用 bfloat16）
            hidden_states = hidden_states.to(dtype=torch.bfloat16)

        if "padding_mask" in kwargs:
             attention_mask = kwargs["padding_mask"]

        # 确保 attention_mask 的 dtype 正确（如果是 bool/uint8，需要转换为 float）
        # attention_mask 在 attention 计算中会与 float 张量相加，所以需要是 float 类型
        if attention_mask is not None:
            if attention_mask.dtype == torch.uint8 or attention_mask.dtype == torch.bool:
                # attention_mask 通常是 bool 或 uint8，但在计算时需要转换为 float
                # 不过，在 transformers 中，attention_mask 通常保持 bool，causal_mask 才是 float
                # 这里我们只确保它不是 uint8（Byte），保持 bool 或转换为 float
                if attention_mask.dtype == torch.uint8:
                    attention_mask = attention_mask.to(dtype=torch.bool)

        # 确保使用 eager attention（避免 Flash Attention 版本不兼容问题）
        try:
            if hasattr(self.self_attn, 'config'):
                original_attn_impl = getattr(self.self_attn.config, '_attn_implementation', None)
                self.self_attn.config._attn_implementation = "eager"
        except Exception:
            pass  # 如果设置失败，继续执行

        # 调用 self_attn 时传递 position_embeddings（与原始实现一致）
        # 注意：self_attn 可能返回 2 或 3 个值，取决于 output_attentions 和 use_cache
        try:
            attn_outputs = self.self_attn(
                hidden_states=hidden_states,
                attention_mask=attention_mask,
                position_ids=position_ids,
                past_key_value=past_key_value,
                output_attentions=output_attentions,
                use_cache=use_cache,
                cache_position=cache_position,
                position_embeddings=position_embeddings,  # 添加 position_embeddings 参数
                **kwargs,  # 传递其他 kwargs（可能包含 position_embeddings）
            )
            # 处理不同的返回值格式
            if isinstance(attn_outputs, tuple):
                if len(attn_outputs) == 3:
                    hidden_states, self_attn_weights, present_key_value = attn_outputs
                elif len(attn_outputs) == 2:
                    hidden_states, self_attn_weights = attn_outputs
                    present_key_value = None
                else:
                    hidden_states = attn_outputs[0]
                    self_attn_weights = attn_outputs[1] if len(attn_outputs) > 1 else None
                    present_key_value = attn_outputs[2] if len(attn_outputs) > 2 else None
            else:
                hidden_states = attn_outputs
                self_attn_weights = None
                present_key_value = None
        except (NameError, AttributeError, ValueError) as e:
            # 如果 Flash Attention 相关错误或解包错误，强制使用 eager 并重试
            if '_flash' in str(e) or 'flash' in str(e).lower() or 'not enough values' in str(e):
                try:
                    if hasattr(self.self_attn, 'config'):
                        self.self_attn.config._attn_implementation = "eager"
                    # 重新调用，这次应该使用 eager
                    attn_outputs = self.self_attn(
                        hidden_states=hidden_states,
                        attention_mask=attention_mask,
                        position_ids=position_ids,
                        past_key_value=past_key_value,
                        output_attentions=output_attentions,
                        use_cache=use_cache,
                        cache_position=cache_position,
                        position_embeddings=position_embeddings,
                        **kwargs,
                    )
                    # 处理不同的返回值格式
                    if isinstance(attn_outputs, tuple):
                        if len(attn_outputs) == 3:
                            hidden_states, self_attn_weights, present_key_value = attn_outputs
                        elif len(attn_outputs) == 2:
                            hidden_states, self_attn_weights = attn_outputs
                            present_key_value = None
                        else:
                            hidden_states = attn_outputs[0]
                            self_attn_weights = attn_outputs[1] if len(attn_outputs) > 1 else None
                            present_key_value = attn_outputs[2] if len(attn_outputs) > 2 else None
                    else:
                        hidden_states = attn_outputs
                        self_attn_weights = None
                        present_key_value = None
                except Exception:
                    raise  # 如果重试仍然失败，抛出原始错误
            else:
                raise  # 如果不是 Flash Attention 错误，直接抛出
        
        # 确保 residual 和 hidden_states 的 dtype 匹配
        if residual.dtype != hidden_states.dtype:
            residual = residual.to(dtype=hidden_states.dtype)
        hidden_states = residual + hidden_states

        # MLP 部分
        residual = hidden_states
        hidden_states = self.post_attention_layernorm(hidden_states)
        
        # [PATCH 1] 入口检查：确保进入 MLP 之前 dtype 与权重匹配
        # 检查 MLP 权重的 dtype（通常 gate_proj 的权重 dtype 就是目标 dtype）
        if hasattr(self.mlp, 'gate_proj') and hasattr(self.mlp.gate_proj, 'weight'):
            target_dtype = self.mlp.gate_proj.weight.dtype
            if hidden_states.dtype != target_dtype:
                hidden_states = hidden_states.to(dtype=target_dtype)
        elif hidden_states.dtype == torch.uint8 or not hidden_states.is_floating_point():
            # 默认使用 bfloat16（量化模型通常使用 bfloat16）
            hidden_states = hidden_states.to(dtype=torch.bfloat16)
        elif hidden_states.dtype != torch.bfloat16:
            # 如果已经是浮点类型但不是 bfloat16，也转换为 bfloat16
            hidden_states = hidden_states.to(dtype=torch.bfloat16)

        hidden_states = self.mlp(hidden_states)
        
        # 确保 residual 和 hidden_states 的 dtype 匹配
        if residual.dtype != hidden_states.dtype:
            residual = residual.to(dtype=hidden_states.dtype)
        hidden_states = residual + hidden_states

        outputs = (hidden_states,)
        if output_attentions: outputs += (self_attn_weights,)
        if use_cache: outputs += (present_key_value,)

        return outputs

    # =================================================================
    # 2. [新增] 修复 GemmaMLP (内部运算防御 - 解决 Linear4bit 输出 uint8 问题)
    # =================================================================
    def robust_mlp_forward(self, x):
        # 原始逻辑是: return self.down_proj(self.act_fn(self.gate_proj(x)) * self.up_proj(x))
        # 我们将其拆解，以便插入类型检查
        
        # 确定目标类型：使用输入类型（通常是 bfloat16），而不是权重存储类型
        # 关键：Linear4bit 的 weight.dtype 可能是 uint8（存储类型），但计算类型应该是 bfloat16
        if x.is_floating_point():
            target_dtype = x.dtype  # 通常是 bfloat16
        else:
            # 如果输入不是浮点，检查是否有 compute_dtype 属性
            if hasattr(self.gate_proj, 'compute_dtype'):
                target_dtype = self.gate_proj.compute_dtype
            else:
                target_dtype = torch.bfloat16  # 默认使用 bfloat16
        
        # 1. 执行 Gate 投影
        gate_out = self.gate_proj(x)
        
        # [PATCH 2] 检查 Gate 输出 (这是直接喂给 GELU 的数据，必须是 float)
        # bitsandbytes Linear4bit 可能返回 uint8，需要强制转换
        if gate_out.dtype == torch.uint8 or not gate_out.is_floating_point():
            gate_out = gate_out.float() if not gate_out.is_floating_point() else gate_out
            gate_out = gate_out.to(dtype=target_dtype)
            
        # 2. 执行 Up 投影
        up_out = self.up_proj(x)
        
        # [PATCH 3] 检查 Up 输出 (虽然不进 GELU，但要参与乘法，类型必须一致)
        if up_out.dtype == torch.uint8 or not up_out.is_floating_point():
            up_out = up_out.float() if not up_out.is_floating_point() else up_out
            up_out = up_out.to(dtype=target_dtype)
            
        # 3. 执行核心计算: act_fn(gate) * up
        # 此时 gate_out 已经被强转为 float，GELU 不会再报错
        intermediate = self.act_fn(gate_out) * up_out
        
        # 4. 执行 Down 投影
        return self.down_proj(intermediate)

    # =================================================================
    # 2.5. [新增] 修复 eager_attention_forward，确保 value_states dtype 正确
    # =================================================================
    def patched_eager_attention_forward(
        module: nn.Module,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        attention_mask: Optional[torch.Tensor],
        scaling: float,
        dropout: float = 0.0,
        **kwargs,
    ):
        """修复后的 eager_attention_forward，确保 dtype 匹配"""
        from transformers.models.gemma.modeling_gemma import repeat_kv
        
        # 确保 value 和 key 的 dtype 正确（如果是 Byte，转换为 query 的 dtype）
        if value.dtype == torch.uint8 or not value.is_floating_point():
            value = value.to(dtype=query.dtype)
        if key.dtype == torch.uint8 or not key.is_floating_point():
            key = key.to(dtype=query.dtype)
        
        # 确保 query, key, value 都是 bfloat16
        target_dtype = torch.bfloat16
        query = query.to(dtype=target_dtype)
        key = key.to(dtype=target_dtype)
        value = value.to(dtype=target_dtype)
        
        key_states = repeat_kv(key, module.num_key_value_groups)
        value_states = repeat_kv(value, module.num_key_value_groups)
        
        # 确保 attention_mask 是浮点类型
        if attention_mask is not None and not attention_mask.is_floating_point():
            attention_mask = attention_mask.to(query.dtype)
        
        attn_weights = torch.matmul(query, key_states.transpose(2, 3)) * scaling
        if attention_mask is not None:
            # 确保 causal_mask 的形状与 attn_weights 匹配
            # attn_weights 的形状: (batch, num_heads, query_len, key_len)
            query_len = attn_weights.shape[-2]
            key_len = attn_weights.shape[-1]
            
            # 按照原始实现的方式处理，但使用 attn_weights 的形状而不是 key_states
            # 因为 attn_weights.shape[-1] = key_states.shape[-2]，但可能由于 repeat_kv 等原因不匹配
            if len(attention_mask.shape) == 4:
                # attention_mask 的形状: (batch, 1, seq_len_q, seq_len_k) 或 (batch, 1, 1, seq_len)
                # 取前 key_len 个元素，并确保 query 维度匹配
                if attention_mask.shape[-1] >= key_len:
                    if attention_mask.shape[-2] >= query_len:
                        causal_mask = attention_mask[:, :, :query_len, :key_len]
                    else:
                        # 如果 query 维度不足，扩展
                        causal_mask = attention_mask[:, :, :, :key_len]
                        if causal_mask.shape[-2] < query_len:
                            pad_size = query_len - causal_mask.shape[-2]
                            causal_mask = torch.nn.functional.pad(causal_mask, (0, 0, 0, pad_size), value=0.0)
                else:
                    # 如果 key 维度不足，扩展
                    causal_mask = attention_mask[:, :, :, :]
                    if causal_mask.shape[-1] < key_len:
                        pad_size = key_len - causal_mask.shape[-1]
                        causal_mask = torch.nn.functional.pad(causal_mask, (0, pad_size, 0, 0), value=0.0)
                    if causal_mask.shape[-2] < query_len:
                        pad_size = query_len - causal_mask.shape[-2]
                        causal_mask = torch.nn.functional.pad(causal_mask, (0, 0, 0, pad_size), value=0.0)
            else:
                # 如果 attention_mask 的形状不是 4D，使用 key_len 而不是 key_states.shape[-2]
                causal_mask = attention_mask[:, :, :, :key_len]
            
            # 最终确保形状完全匹配
            if causal_mask.shape != attn_weights.shape:
                # 如果仍然不匹配，强制匹配
                if causal_mask.shape[-1] != attn_weights.shape[-1]:
                    if causal_mask.shape[-1] > attn_weights.shape[-1]:
                        causal_mask = causal_mask[:, :, :, :attn_weights.shape[-1]]
                    else:
                        pad_size = attn_weights.shape[-1] - causal_mask.shape[-1]
                        causal_mask = torch.nn.functional.pad(causal_mask, (0, pad_size, 0, 0), value=0.0)
                if causal_mask.shape[-2] != attn_weights.shape[-2]:
                    if causal_mask.shape[-2] > attn_weights.shape[-2]:
                        causal_mask = causal_mask[:, :, :attn_weights.shape[-2], :]
                    else:
                        pad_size = attn_weights.shape[-2] - causal_mask.shape[-2]
                        causal_mask = torch.nn.functional.pad(causal_mask, (0, 0, 0, pad_size), value=0.0)
            
            attn_weights = attn_weights + causal_mask
        
        # Softmax 在 float32 上计算，然后转换为 query 的 dtype（bfloat16）
        attn_weights = nn.functional.softmax(attn_weights, dim=-1, dtype=torch.float32).to(query.dtype)
        attn_weights = nn.functional.dropout(attn_weights, p=dropout, training=module.training)
        
        # 确保 attn_weights 和 value_states 的 dtype 匹配
        if attn_weights.dtype != value_states.dtype:
            attn_weights = attn_weights.to(dtype=value_states.dtype)
        
        attn_output = torch.matmul(attn_weights, value_states)
        attn_output = attn_output.transpose(1, 2).contiguous()
        
        return attn_output, attn_weights
    
    # 替换 transformers 中的 eager_attention_forward
    import transformers.models.gemma.modeling_gemma as gemma_modeling
    gemma_modeling.eager_attention_forward = patched_eager_attention_forward
    
    # 应用 Monkey Patch
    GemmaDecoderLayer.forward = robust_decoder_layer_forward
    GemmaMLP.forward = robust_mlp_forward  # <--- 关键新增
    # 注意：暂时不修复 GemmaAttention，因为问题可能在其他地方
    
    GemmaDecoderLayer._mlp_dtype_patch_applied = True  # 标记已应用
    GemmaMLP._mlp_dtype_patch_applied = True
    
    print(f"[Patch Applied] V2 Deep Fix applied to GemmaDecoderLayer AND GemmaMLP.")
    print(f"[Patch] Fixed Linear4bit output dtype issue (gate_proj/up_proj -> bfloat16)")
    
    # =================================================================
    # 3. [新增] 修复 PI05Model.sample_actions 强制使用 eager attention
    # =================================================================
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Model
        
        if hasattr(PI05Model, '_attention_patch_applied'):
            print("[Patch] Attention implementation patch already applied to PI05Model")
        else:
            original_sample_actions = PI05Model.sample_actions
            
            def sample_actions_patched(self, images, img_masks, tokens, masks, **kwargs):
                """修复后的 sample_actions，强制使用 eager attention"""
                # 在调用前强制设置为 eager（避免 Flash Attention 版本不兼容）
                try:
                    if hasattr(self, 'paligemma_with_expert'):
                        paligemma = self.paligemma_with_expert.paligemma
                        if hasattr(paligemma, 'language_model'):
                            lm = paligemma.language_model
                            # 处理 PEFT 包装
                            if hasattr(lm, 'get_base_model'):
                                base_model = lm.get_base_model()
                                if hasattr(base_model, 'config'):
                                    base_model.config._attn_implementation = "eager"
                            elif hasattr(lm, 'base_model') and hasattr(lm.base_model, 'config'):
                                lm.base_model.config._attn_implementation = "eager"
                            elif hasattr(lm, 'config'):
                                lm.config._attn_implementation = "eager"
                except Exception:
                    pass  # 如果设置失败，继续执行（可能已经设置过了）
                
                # 调用原始方法
                return original_sample_actions(self, images, img_masks, tokens, masks, **kwargs)
            
            PI05Model.sample_actions = sample_actions_patched
            PI05Model._attention_patch_applied = True
            print("[Patch Applied] PI05Model.sample_actions patched to force eager attention")
    except ImportError:
        print("[Patch] Could not import PI05Model, skipping attention patch")
    except Exception as e:
        print(f"[Patch] Failed to patch PI05Model.sample_actions: {e}")
    
    return model
