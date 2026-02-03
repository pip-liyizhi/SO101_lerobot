#!/usr/bin/env python3
"""
黑屏摄像头观察处理器
不修改源码，通过观察处理器为缺失的摄像头添加黑屏图像
"""

import numpy as np
from typing import Any
from lerobot.processor.core import EnvTransition, TransitionKey
from lerobot.processor.pipeline import ObservationProcessorStep, ProcessorStepRegistry


@ProcessorStepRegistry.register(name="add_black_cameras")
class AddBlackCamerasProcessorStep(ObservationProcessorStep):
    """
    为缺失的摄像头添加黑屏图像的观察处理器
    
    不修改源码，通过注册到 ProcessorStepRegistry 来使用
    """
    
    def __init__(self, black_cameras: list[str] | None = None, width: int = 640, height: int = 480):
        """
        初始化处理器
        
        Args:
            black_cameras: 需要添加黑屏图像的摄像头名称列表
                          如果为 None，默认使用 Pi0.5 需要的三个摄像头
            width: 黑屏图像宽度（默认 640）
            height: 黑屏图像高度（默认 480）
        """
        if black_cameras is None:
            # Pi0.5 需要的三个摄像头
            black_cameras = ['left_wrist_0_rgb', 'right_wrist_0_rgb']
        
        self.black_cameras = black_cameras
        self.width = width
        self.height = height
        self._black_image = np.zeros((height, width, 3), dtype=np.uint8)
    
    def observation(self, observation: dict[str, Any]) -> dict[str, Any]:
        """
        为缺失的摄像头添加黑屏图像
        
        Args:
            observation: 原始观察字典
            
        Returns:
            更新后的观察字典，包含黑屏图像
        """
        new_observation = dict(observation)
        
        # 获取 base_0_rgb 的图像尺寸（如果存在）
        if 'base_0_rgb' in new_observation:
            base_image = new_observation['base_0_rgb']
            if isinstance(base_image, np.ndarray) and len(base_image.shape) >= 2:
                height, width = base_image.shape[:2]
                # 如果尺寸不同，更新黑屏图像
                if height != self.height or width != self.width:
                    self.height = height
                    self.width = width
                    self._black_image = np.zeros((height, width, 3), dtype=np.uint8)
        else:
            # 如果没有 base_0_rgb，使用默认尺寸
            if self._black_image is None or self._black_image.size == 0:
                self._black_image = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        
        # 为缺失的摄像头添加黑屏图像
        for cam_name in self.black_cameras:
            if cam_name not in new_observation:
                black_img = self._black_image.copy()
                new_observation[cam_name] = black_img
                # 调试信息（只在第一次添加时打印）
                if not hasattr(self, '_debug_printed'):
                    print(f"✓ 黑屏摄像头处理器: 为 {cam_name} 添加黑屏图像 (尺寸: {black_img.shape})")
                    self._debug_printed = True
        
        return new_observation
    
    def get_config(self) -> dict[str, Any]:
        """返回处理器配置"""
        return {
            "black_cameras": self.black_cameras,
            "width": self.width,
            "height": self.height
        }
    
    def transform_features(
        self, features: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, Any]]:
        """
        更新特征定义，添加黑屏摄像头的特征
        
        Args:
            features: 原始特征字典
            
        Returns:
            更新后的特征字典
        """
        # 获取 base_0_rgb 的特征（如果存在）
        base_cam_feature = None
        if 'observation' in features and 'base_0_rgb' in features['observation']:
            base_cam_feature = features['observation']['base_0_rgb']
        
        # 为缺失的摄像头添加特征定义
        if 'observation' not in features:
            features['observation'] = {}
        
        for cam_name in self.black_cameras:
            if cam_name not in features['observation']:
                if base_cam_feature is not None:
                    # 使用 base_0_rgb 的特征定义
                    features['observation'][cam_name] = base_cam_feature
                else:
                    # 使用默认特征定义
                    features['observation'][cam_name] = {
                        'shape': (self.height, self.width, 3),
                        'type': 'VISUAL'
                    }
        
        return features
