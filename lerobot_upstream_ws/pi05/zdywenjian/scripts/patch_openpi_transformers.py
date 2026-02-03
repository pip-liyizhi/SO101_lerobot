import importlib.util
import sys
from pathlib import Path

import torch


def _install_masking_utils_shim():
    if "transformers.masking_utils" in sys.modules:
        return

    # Minimal shim for OpenPI's modeling_gemma dependency.
    class _MaskingUtilsModule:
        @staticmethod
        def create_causal_mask(config, input_embeds, attention_mask, cache_position, past_key_values, position_ids):
            del config, position_ids
            dtype, device = input_embeds.dtype, input_embeds.device
            batch_size, sequence_length = input_embeds.shape[:2]

            if attention_mask is not None and attention_mask.dim() == 4:
                return attention_mask

            past_seen_tokens = past_key_values.get_seq_length() if past_key_values is not None else 0
            target_length = (
                attention_mask.shape[-1]
                if isinstance(attention_mask, torch.Tensor)
                else past_seen_tokens + sequence_length + 1
            )

            if cache_position is None:
                cache_position = torch.arange(
                    past_seen_tokens, past_seen_tokens + sequence_length, device=device
                )

            min_dtype = torch.finfo(dtype).min
            causal_mask = torch.full(
                (sequence_length, target_length), fill_value=min_dtype, dtype=dtype, device=device
            )
            if sequence_length != 1:
                causal_mask = torch.triu(causal_mask, diagonal=1)

            causal_mask *= torch.arange(target_length, device=device) > cache_position.reshape(-1, 1)
            causal_mask = causal_mask[None, None, :, :].expand(batch_size, 1, -1, -1)

            if attention_mask is not None:
                mask_length = attention_mask.shape[-1]
                causal_mask = causal_mask.clone()
                padding_mask = causal_mask[:, :, :, :mask_length] + attention_mask[:, None, None, :].to(
                    causal_mask.device
                )
                padding_mask = padding_mask == 0
                causal_mask[:, :, :, :mask_length] = causal_mask[:, :, :, :mask_length].masked_fill(
                    padding_mask, min_dtype
                )

            return causal_mask

    sys.modules["transformers.masking_utils"] = _MaskingUtilsModule()


def _install_modeling_layers_shim():
    if "transformers.modeling_layers" in sys.modules:
        return

    class _ModelingLayersModule:
        class GradientCheckpointingLayer(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.gradient_checkpointing = False

            def _set_gradient_checkpointing(self, enable: bool = True):
                self.gradient_checkpointing = enable

    sys.modules["transformers.modeling_layers"] = _ModelingLayersModule()


def _load_module(module_name: str, file_path: Path):
    if not file_path.exists():
        raise FileNotFoundError(f"OpenPI file not found: {file_path}")

    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to create spec for {module_name} at {file_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def patch_transformers_with_openpi():
    _install_masking_utils_shim()
    _install_modeling_layers_shim()

    # Ensure missing helpers exist for OpenPI's transformers replacement.
    import transformers.utils as tf_utils

    if not hasattr(tf_utils, "auto_docstring"):
        def auto_docstring(obj=None, **_kwargs):
            if callable(obj):
                return obj
            def _wrap(func):
                return func
            return _wrap
        tf_utils.auto_docstring = auto_docstring

    if not hasattr(tf_utils, "can_return_tuple"):
        def can_return_tuple(func=None, **_kwargs):
            if callable(func):
                return func
            def _wrap(f):
                return f
            return _wrap
        tf_utils.can_return_tuple = can_return_tuple

    if not hasattr(tf_utils, "LossKwargs"):
        class LossKwargs:  # minimal placeholder
            pass
        tf_utils.LossKwargs = LossKwargs
    base = Path(
        "/home/leaprobotics002/project/lerobot_upstream_ws/pi05/openpi/src/"
        "openpi/models_pytorch/transformers_replace/models"
    )

    module_map = {
        "transformers.models.gemma.modeling_gemma": base / "gemma" / "modeling_gemma.py",
        "transformers.models.paligemma.modeling_paligemma": base / "paligemma" / "modeling_paligemma.py",
        "transformers.models.siglip.modeling_siglip": base / "siglip" / "modeling_siglip.py",
        "transformers.models.siglip.check": base / "siglip" / "check.py",
    }

    loaded = {}
    for module_name, file_path in module_map.items():
        loaded[module_name] = _load_module(module_name, file_path)

    # Attach to parent packages so downstream imports resolve cleanly.
    import transformers.models.gemma as gemma_pkg
    import transformers.models.paligemma as paligemma_pkg
    import transformers.models.siglip as siglip_pkg

    gemma_pkg.modeling_gemma = loaded["transformers.models.gemma.modeling_gemma"]
    paligemma_pkg.modeling_paligemma = loaded["transformers.models.paligemma.modeling_paligemma"]
    siglip_pkg.modeling_siglip = loaded["transformers.models.siglip.modeling_siglip"]
    siglip_pkg.check = loaded["transformers.models.siglip.check"]


patch_transformers_with_openpi()
