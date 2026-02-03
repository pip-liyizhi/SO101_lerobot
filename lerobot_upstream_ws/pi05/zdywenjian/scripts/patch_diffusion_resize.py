"""
训练前应用：为 DiffusionPolicy.forward 在 stack 前对多相机图像做统一 resize，
解决合并数据集中不同 round 分辨率不一致（如 480x640 与 400x640）导致的 stack 报错。
"""
import torch.nn.functional as F
from lerobot.utils.constants import OBS_IMAGES


def _resize_obs_images(batch, image_features, target_size):
    """将 batch 中所有 image feature 的 tensor 统一 resize 到 target_size (H, W)."""
    for key in image_features:
        if key not in batch:
            continue
        x = batch[key]
        if x.dim() == 5:  # (B, T, C, H, W)
            B, T, C, H, W = x.shape
            x = x.reshape(B * T, C, H, W)
            x = F.interpolate(x, size=target_size, mode="bilinear", align_corners=False)
            x = x.reshape(B, T, C, *target_size)
        elif x.dim() == 4:  # (B, C, H, W)
            x = F.interpolate(x, size=target_size, mode="bilinear", align_corners=False)
        batch[key] = x
    return batch


def apply_patches():
    from lerobot.policies.diffusion import modeling_diffusion

    DiffusionPolicy = modeling_diffusion.DiffusionPolicy
    _original_forward = DiffusionPolicy.forward

    # 使用 crop_shape 作为统一尺寸（与 config 一致），若为 (84,84) 可改为 (224,224) 保留分辨率
    TARGET_SIZE = (224, 224)

    def _patched_forward(self, batch):
        if self.config.image_features:
            batch = dict(batch)
            # 先统一 resize 再 stack，避免多相机分辨率不一致
            batch = _resize_obs_images(
                batch, list(self.config.image_features), TARGET_SIZE
            )
            batch[OBS_IMAGES] = torch.stack(
                [batch[key] for key in self.config.image_features], dim=-4
            )
        return self.diffusion.compute_loss(batch), None

    import torch
    # 在 patched_forward 里用 self.diffusion，需要确保是原 forward 逻辑
    def _patched_forward_impl(self, batch):
        if self.config.image_features:
            batch = dict(batch)
            batch = _resize_obs_images(
                batch, list(self.config.image_features), TARGET_SIZE
            )
            batch[OBS_IMAGES] = torch.stack(
                [batch[key] for key in self.config.image_features], dim=-4
            )
        loss = self.diffusion.compute_loss(batch)
        return loss, None

    DiffusionPolicy.forward = _patched_forward_impl
    print("✓ 已应用 DiffusionPolicy 多相机 resize 补丁 (target_size=224x224)")


if __name__ == "__main__":
    apply_patches()
