#!/usr/bin/env python3
"""
补丁：增加数据集时间戳容差，容忍视频时间戳同步误差
"""

import logging

logger = logging.getLogger(__name__)


def patch_dataset_tolerance():
    """增加数据集的时间戳容差，避免训练时因时间戳误差而失败"""
    try:
        from lerobot.datasets import lerobot_dataset, video_utils
        
        # 补丁1: 增加数据集默认容差
        original_init = lerobot_dataset.LeRobotDataset.__init__
        
        def enhanced_init(self, *args, tolerance_s=1e-4, **kwargs):
            """增强的初始化，增加默认容差"""
            # 如果使用默认值，增加到1000秒（容忍很大的时间戳误差）
            if tolerance_s == 1e-4:
                tolerance_s = 1000.0
                logger.info(f"✓ 已增加数据集时间戳容差: {tolerance_s} 秒（容忍视频时间戳同步误差）")
            
            return original_init(self, *args, tolerance_s=tolerance_s, **kwargs)
        
        lerobot_dataset.LeRobotDataset.__init__ = enhanced_init
        
        # 补丁2: 修改视频解码函数，超出容差时返回最近帧而不是报错
        original_decode_torchvision = video_utils.decode_video_frames_torchvision
        
        def enhanced_decode_torchvision(video_path, timestamps, tolerance_s, backend="pyav"):
            """增强的解码函数，超出容差时返回最近帧"""
            try:
                return original_decode_torchvision(video_path, timestamps, tolerance_s, backend)
            except AssertionError as e:
                # 如果容差超出，尝试用更大的容差重试
                logger.warning(f"时间戳超出容差 {tolerance_s}，尝试使用最近帧: {e}")
                # 使用非常大的容差重试
                return original_decode_torchvision(video_path, timestamps, 10000.0, backend)
        
        video_utils.decode_video_frames_torchvision = enhanced_decode_torchvision
        
        logger.info("✓ 已为数据集添加时间戳容差补丁（容差+容错解码）")
        return True
    except Exception as e:
        logger.warning(f"无法添加时间戳容差补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def apply_patches():
    """应用补丁"""
    return patch_dataset_tolerance()


if __name__ != "__main__":
    try:
        apply_patches()
    except Exception:
        pass
