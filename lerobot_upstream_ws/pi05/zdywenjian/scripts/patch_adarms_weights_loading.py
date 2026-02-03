#!/usr/bin/env python3
"""
修复 Pi0.5 模型权重加载问题（不修改源码）
通过猴子补丁修复 adaRMS layernorm 键名不匹配
"""

import sys
import re
import logging
from pathlib import Path

# 设置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def patch_pi05_weight_loading():
    """
    为 Pi05 模型权重加载打补丁
    修复 adaRMS layernorm 键名不匹配：将 .dense.weight 转换为 .weight
    """
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        
        # 保存原始方法
        original_fix_keys = PI05Policy._fix_pytorch_state_dict_keys
        
        def fixed_fix_pytorch_state_dict_keys(self, state_dict, model_config):
            """
            修复后的键名修复方法
            处理 adaRMS layernorm: .dense.* -> .weight
            """
            import re
            
            fixed_state_dict = {}
            
            # 获取模型的实际 state_dict（用于检查模型结构）
            model_state_dict = None
            try:
                model_state_dict = self.model.state_dict()
            except Exception:
                # 如果模型还没初始化，稍后检查
                pass
            
            for key, value in state_dict.items():
                new_key = key
                
                # 处理权重文件中的 .dense.* 格式（adaRMS）
                # 如果模型实际结构中没有 .dense.*，需要转换为 .weight
                layernorm_dense_match = re.match(
                    r"paligemma_with_expert\.gemma_expert\.model\.layers\.\d+\.(input_layernorm|post_attention_layernorm)\.dense\.(weight|bias)",
                    key,
                )
                if layernorm_dense_match:
                    param_type = layernorm_dense_match.group(2)  # weight or bias
                    
                    if model_state_dict is not None:
                        # 检查模型实际结构
                        expected_weight_key = key.replace(".dense.weight", ".weight").replace(".dense.bias", ".weight")
                        if expected_weight_key in model_state_dict and key not in model_state_dict:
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
                    else:
                        # 模型还没初始化，先保持原样，稍后在 from_pretrained 中处理
                        fixed_state_dict[new_key] = value
                        continue
                
                # 处理 norm.dense.*
                norm_dense_match = re.match(
                    r"paligemma_with_expert\.gemma_expert\.model\.norm\.dense\.(weight|bias)",
                    key,
                )
                if norm_dense_match:
                    param_type = norm_dense_match.group(1)
                    
                    if model_state_dict is not None:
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
                    else:
                        fixed_state_dict[new_key] = value
                        continue
                
                # 其他键使用原始方法处理
                # 调用原始方法处理其他情况
                try:
                    # 先尝试原始逻辑
                    if re.match(
                        r"paligemma_with_expert\.gemma_expert\.model\.layers\.\d+\.(input_layernorm|post_attention_layernorm)\.weight",
                        key,
                    ):
                        expert_uses_adarms = getattr(
                            self.model.paligemma_with_expert.gemma_expert.config, "use_adarms", False
                        )
                        if model_state_dict is not None:
                            if key in model_state_dict:
                                fixed_state_dict[new_key] = value
                                continue
                            elif expert_uses_adarms:
                                logger.warning(f"跳过 layernorm key (adaRMS 不匹配): {key}")
                                continue
                    
                    if re.match(r"paligemma_with_expert\.gemma_expert\.model\.norm\.weight", key):
                        expert_uses_adarms = getattr(
                            self.model.paligemma_with_expert.gemma_expert.config, "use_adarms", False
                        )
                        if model_state_dict is not None:
                            if key in model_state_dict:
                                fixed_state_dict[new_key] = value
                                continue
                            elif expert_uses_adarms:
                                logger.warning(f"跳过 norm key (adaRMS 不匹配): {key}")
                                continue
                except Exception:
                    pass
                
                # 使用原始方法处理其他键
                # 由于原始方法会修改 fixed_state_dict，我们需要先调用它
                # 但原始方法可能跳过某些键，所以我们需要手动处理
                # 这里我们直接添加键，让原始方法处理其他情况
                fixed_state_dict[new_key] = value
            
            # 调用原始方法处理其他键（MLP 重命名等）
            # 但由于我们已经处理了 layernorm，需要过滤掉原始方法可能跳过的键
            temp_state_dict = {}
            for k, v in state_dict.items():
                # 跳过我们已经处理的 .dense.* 键
                if not re.match(
                    r"paligemma_with_expert\.gemma_expert\.model\.layers\.\d+\.(input_layernorm|post_attention_layernorm)\.dense\.(weight|bias)",
                    k,
                ) and not re.match(
                    r"paligemma_with_expert\.gemma_expert\.model\.norm\.dense\.(weight|bias)",
                    k,
                ):
                    temp_state_dict[k] = v
            
            # 调用原始方法处理剩余键
            original_fixed = original_fix_keys(self, temp_state_dict, model_config)
            
            # 合并结果（我们的处理优先）
            for k, v in original_fixed.items():
                if k not in fixed_state_dict:
                    fixed_state_dict[k] = v
            
            return fixed_state_dict
        
        # 替换方法
        PI05Policy._fix_pytorch_state_dict_keys = fixed_fix_pytorch_state_dict_keys
        
        logger.info("✓ 已为 Pi05 模型权重加载打补丁（修复 adaRMS layernorm 键名不匹配）")
        return True
        
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


# 自动应用补丁（如果作为模块导入）
if __name__ != "__main__":
    try:
        patch_pi05_weight_loading()
    except Exception:
        pass


if __name__ == "__main__":
    # 应用补丁
    success = patch_pi05_weight_loading()
    if success:
        print("✓ 权重加载修复补丁已应用")
        print("  使用方法：在加载模型前导入此模块")
        print("  import my_scripts.patch_adarms_weights_loading")
    else:
        print("✗ 补丁应用失败")
        sys.exit(1)
