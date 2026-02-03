#!/usr/bin/env python3
"""
修复 PI05 权重加载的 key 映射与形状不匹配（不修改源码）
"""

import logging

logger = logging.getLogger(__name__)


def patch_pi05_state_dict():
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        import torch

        original_fix = PI05Policy._fix_pytorch_state_dict_keys

        def _fix_pytorch_state_dict_keys_patched(self, state_dict, model_config):
            fixed = original_fix(self, state_dict, model_config)
            remapped = {}

            for key, value in fixed.items():
                new_key = key

                # 修正 paligemma 语言模型路径：paligemma.model.language_model -> paligemma.language_model.model
                if key.startswith("paligemma_with_expert.paligemma.model.language_model."):
                    new_key = key.replace(
                        "paligemma_with_expert.paligemma.model.language_model.",
                        "paligemma_with_expert.paligemma.language_model.model.",
                    )

                # 修正 vision tower 路径：paligemma.model.vision_tower -> paligemma.vision_tower
                if key.startswith("paligemma_with_expert.paligemma.model.vision_tower."):
                    new_key = key.replace(
                        "paligemma_with_expert.paligemma.model.vision_tower.",
                        "paligemma_with_expert.paligemma.vision_tower.",
                    )

                # 修正多模态投影层路径：paligemma.model.multi_modal_projector -> paligemma.multi_modal_projector
                if key.startswith("paligemma_with_expert.paligemma.model.multi_modal_projector."):
                    new_key = key.replace(
                        "paligemma_with_expert.paligemma.model.multi_modal_projector.",
                        "paligemma_with_expert.paligemma.multi_modal_projector.",
                    )

                # 修正 paligemma lm_head 路径
                if key.startswith("paligemma_with_expert.paligemma.lm_head."):
                    new_key = key.replace(
                        "paligemma_with_expert.paligemma.lm_head.",
                        "paligemma_with_expert.paligemma.language_model.lm_head.",
                    )

                remapped[new_key] = value

            # 如果缺少 embed_tokens，用 lm_head 权重回填（Gemma 系列常用权重绑定）
            embed_key = "paligemma_with_expert.paligemma.language_model.model.embed_tokens.weight"
            lm_key = "paligemma_with_expert.paligemma.language_model.lm_head.weight"
            if embed_key not in remapped and lm_key in remapped:
                remapped[embed_key] = remapped[lm_key]
                logger.info("✓ 补齐 embed_tokens.weight（使用 paligemma lm_head 权重）")

            # 处理 adaRMS -> RMSNorm 形状不匹配：2D -> 1D
            try:
                model_state = self.model.state_dict()
                for k, v in list(remapped.items()):
                    if k in model_state:
                        expected = model_state[k]
                        if (
                            torch.is_tensor(v)
                            and torch.is_tensor(expected)
                            and v.ndim == 2
                            and expected.ndim == 1
                            and v.shape[-1] == expected.shape[0]
                        ):
                            remapped[k] = v.mean(dim=0)
                            logger.warning(f"✓ adaRMS -> RMSNorm 降维: {k} ({tuple(v.shape)} -> {tuple(expected.shape)})")
            except Exception as e:
                logger.warning(f"⚠ adaRMS 降维处理失败: {e}")

            return remapped

        PI05Policy._fix_pytorch_state_dict_keys = _fix_pytorch_state_dict_keys_patched
        logger.info("✓ 已为 PI05 权重 key 映射打补丁")
        return True
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback

        traceback.print_exc()
        return False


def apply_patches():
    return patch_pi05_state_dict()


if __name__ != "__main__":
    try:
        apply_patches()
    except Exception:
        pass

if __name__ == "__main__":
    success = apply_patches()
    if success:
        print("✓ PI05 权重修复补丁已应用")
    else:
        raise SystemExit(1)
