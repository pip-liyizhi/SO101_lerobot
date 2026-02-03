#!/usr/bin/env python3
"""
修复 Pi0.5 模型权重加载问题
将 adaRMS 格式的 .dense.* 键转换为 .weight 键
"""

import sys
import re
import logging
from pathlib import Path

# 添加工作空间路径
workspace_path = Path(__file__).parent.parent
sys.path.insert(0, str(workspace_path))

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def fix_pytorch_state_dict_keys_for_adarms(state_dict, model):
    """
    修复 adaRMS layernorm 键名不匹配问题
    
    当权重文件使用 .dense.* 格式，但模型期望 .weight 格式时，
    将 .dense.weight 和 .dense.bias 合并为 .weight
    """
    import torch
    
    fixed_state_dict = {}
    
    for key, value in state_dict.items():
        new_key = key
        
        # 处理 gemma_expert 的 layernorm: .dense.* -> .weight
        # 当模型没有 adaRMS 但权重文件有 .dense.* 时
        layernorm_dense_match = re.match(
            r"paligemma_with_expert\.gemma_expert\.model\.layers\.\d+\.(input_layernorm|post_attention_layernorm)\.dense\.(weight|bias)",
            key,
        )
        
        if layernorm_dense_match:
            layer_type = layernorm_dense_match.group(1)  # input_layernorm or post_attention_layernorm
            param_type = layernorm_dense_match.group(2)  # weight or bias
            
            # 检查模型实际结构
            # 如果模型中没有 .dense.* 键，说明模型不使用 adaRMS
            # 需要将 .dense.weight 转换为 .weight
            model_state_dict = model.model.state_dict()
            expected_dense_key = key
            expected_weight_key = key.replace(".dense.weight", ".weight").replace(".dense.bias", ".weight")
            
            if expected_weight_key in model_state_dict and expected_dense_key not in model_state_dict:
                # 模型期望 .weight，但权重文件有 .dense.*
                if param_type == "weight":
                    # 将 .dense.weight 转换为 .weight
                    new_key = key.replace(".dense.weight", ".weight")
                    logger.info(f"转换 adaRMS layernorm: {key} -> {new_key}")
                    fixed_state_dict[new_key] = value
                    continue
                elif param_type == "bias":
                    # adaRMS 的 .dense.bias 在非 adaRMS 模型中不存在，跳过
                    logger.warning(f"跳过 adaRMS layernorm bias (模型不使用 adaRMS): {key}")
                    continue
            else:
                # 模型期望 .dense.*，保持原样
                fixed_state_dict[new_key] = value
                continue
        
        # 处理 norm.dense.*
        norm_dense_match = re.match(
            r"paligemma_with_expert\.gemma_expert\.model\.norm\.dense\.(weight|bias)",
            key,
        )
        
        if norm_dense_match:
            param_type = norm_dense_match.group(1)
            model_state_dict = model.model.state_dict()
            expected_weight_key = key.replace(".dense.weight", ".weight").replace(".dense.bias", ".weight")
            
            if expected_weight_key in model_state_dict and key not in model_state_dict:
                if param_type == "weight":
                    new_key = key.replace(".dense.weight", ".weight")
                    logger.info(f"转换 adaRMS norm: {key} -> {new_key}")
                    fixed_state_dict[new_key] = value
                    continue
                elif param_type == "bias":
                    logger.warning(f"跳过 adaRMS norm bias (模型不使用 adaRMS): {key}")
                    continue
            else:
                fixed_state_dict[new_key] = value
                continue
        
        # 其他键保持原样
        fixed_state_dict[new_key] = value
    
    return fixed_state_dict


def patch_model_loading():
    """
    为模型加载打补丁，修复 adaRMS layernorm 键名不匹配
    """
    from lerobot.policies.pi05.modeling_pi05 import PI05Policy
    
    # 保存原始方法
    original_fix_keys = PI05Policy._fix_pytorch_state_dict_keys
    
    def fixed_fix_pytorch_state_dict_keys(self, state_dict, model_config):
        """
        修复后的键名修复方法，处理 adaRMS layernorm 转换
        """
        # 先调用原始方法
        fixed_state_dict = original_fix_keys(self, state_dict, model_config)
        
        # 然后处理 adaRMS layernorm 转换
        # 注意：这里需要访问 self.model，但此时模型可能还没完全初始化
        # 所以我们需要在 from_pretrained 中处理
        
        return fixed_state_dict
    
    # 替换方法
    PI05Policy._fix_pytorch_state_dict_keys = fixed_fix_pytorch_state_dict_keys
    
    # 同时需要修改 from_pretrained 方法
    original_from_pretrained = PI05Policy.from_pretrained
    
    @classmethod
    def from_pretrained_patched(cls, pretrained_name_or_path, **kwargs):
        """
        修复后的 from_pretrained，在加载权重后修复 adaRMS layernorm 键名
        """
        # 先调用原始方法（但不加载权重）
        strict = kwargs.pop('strict', True)
        
        # 创建模型（不加载权重）
        config = kwargs.get('config')
        if config is None:
            from lerobot.configs.policies import PreTrainedConfig
            config = PreTrainedConfig.from_pretrained(
                pretrained_name_or_path=pretrained_name_or_path,
                local_files_only=kwargs.get('local_files_only', False),
            )
        
        model = cls(config, **{k: v for k, v in kwargs.items() if k != 'config'})
        
        # 加载权重
        try:
            from transformers.utils import cached_file
            from safetensors.torch import load_file
            
            resolved_file = cached_file(
                pretrained_name_or_path,
                "model.safetensors",
                cache_dir=kwargs.get("cache_dir"),
                force_download=kwargs.get("force_download", False),
                resume_download=kwargs.get("resume_download"),
                proxies=kwargs.get("proxies"),
                use_auth_token=kwargs.get("use_auth_token"),
                revision=kwargs.get("revision"),
                local_files_only=kwargs.get("local_files_only", False),
            )
            
            original_state_dict = load_file(resolved_file)
            print("✓ Loaded state dict from model.safetensors")
            
            # 先使用原始方法修复
            fixed_state_dict = model._fix_pytorch_state_dict_keys(original_state_dict, model.config)
            
            # 然后处理 adaRMS layernorm 转换
            # 检查模型实际结构
            model_state_dict = model.model.state_dict()
            
            # 处理 .dense.* -> .weight 转换
            final_state_dict = {}
            for key, value in fixed_state_dict.items():
                new_key = key
                
                # 检查是否是 gemma_expert 的 layernorm.dense.*
                if re.match(
                    r"model\.paligemma_with_expert\.gemma_expert\.model\.layers\.\d+\.(input_layernorm|post_attention_layernorm)\.dense\.(weight|bias)",
                    key,
                ):
                    # 尝试转换为 .weight
                    weight_key = key.replace(".dense.weight", ".weight").replace(".dense.bias", ".weight")
                    if weight_key in model_state_dict and key not in model_state_dict:
                        if ".dense.weight" in key:
                            new_key = weight_key
                            logger.info(f"转换 adaRMS layernorm: {key} -> {new_key}")
                        elif ".dense.bias" in key:
                            # 跳过 bias，非 adaRMS 模型不需要
                            logger.warning(f"跳过 adaRMS layernorm bias: {key}")
                            continue
                
                # 检查是否是 norm.dense.*
                if re.match(
                    r"model\.paligemma_with_expert\.gemma_expert\.model\.norm\.dense\.(weight|bias)",
                    key,
                ):
                    weight_key = key.replace(".dense.weight", ".weight").replace(".dense.bias", ".weight")
                    if weight_key in model_state_dict and key not in model_state_dict:
                        if ".dense.weight" in key:
                            new_key = weight_key
                            logger.info(f"转换 adaRMS norm: {key} -> {new_key}")
                        elif ".dense.bias" in key:
                            logger.warning(f"跳过 adaRMS norm bias: {key}")
                            continue
                
                final_state_dict[new_key] = value
            
            # 添加 "model." 前缀（如果需要）
            remapped_state_dict = {}
            for key, value in final_state_dict.items():
                if not key.startswith("model."):
                    new_key = f"model.{key}"
                    remapped_state_dict[new_key] = value
                else:
                    remapped_state_dict[key] = value
            
            # 加载权重
            missing_keys, unexpected_keys = model.load_state_dict(remapped_state_dict, strict=strict)
            
            if missing_keys:
                print(f"Missing keys when loading state dict: {len(missing_keys)} keys")
                if len(missing_keys) <= 10:
                    for key in missing_keys:
                        print(f"  - {key}")
                else:
                    for key in missing_keys[:10]:
                        print(f"  - {key}")
                    print(f"  ... and {len(missing_keys) - 10} more")
            
            if unexpected_keys:
                print(f"Unexpected keys when loading state dict: {len(unexpected_keys)} keys")
                if len(unexpected_keys) <= 10:
                    for key in unexpected_keys:
                        print(f"  - {key}")
                else:
                    for key in unexpected_keys[:10]:
                        print(f"  - {key}")
                    print(f"  ... and {len(unexpected_keys) - 10} more")
            
            if not missing_keys and not unexpected_keys:
                print("All keys loaded successfully!")
        
        except Exception as e:
            print(f"Warning: Could not load weights: {e}")
            import traceback
            traceback.print_exc()
        
        return model
    
    # 替换方法
    PI05Policy.from_pretrained = from_pretrained_patched
    
    logger.info("✓ 已为模型加载打补丁（修复 adaRMS layernorm 键名不匹配）")


if __name__ == "__main__":
    # 应用补丁
    patch_model_loading()
    print("✓ 权重加载修复补丁已应用")
    print("  使用方法：在加载模型前导入此模块")
