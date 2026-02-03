#!/usr/bin/env python3
"""
安全地设置黑屏摄像头支持（不修改源码）
通过包装函数和观察处理器实现
"""

import sys
from pathlib import Path

# 导入自定义处理器（必须在导入 lerobot 之前）
processor_path = Path(__file__).parent / "black_cameras_processor.py"
if processor_path.exists():
    import importlib.util
    spec = importlib.util.spec_from_file_location("black_cameras_processor", processor_path)
    processor_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(processor_module)
    AddBlackCamerasProcessorStep = processor_module.AddBlackCamerasProcessorStep
else:
    AddBlackCamerasProcessorStep = None


def make_robot_observation_processor_with_black_cameras():
    """
    创建带黑屏摄像头支持的观察处理器
    
    不修改源码，通过包装默认处理器来实现
    """
    from lerobot.processor.factory import make_default_robot_observation_processor
    from lerobot.processor.pipeline import RobotProcessorPipeline
    from lerobot.processor.core import RobotObservation
    from lerobot.processor.converters import observation_to_transition, transition_to_observation
    
    # 获取默认处理器
    default_processor = make_default_robot_observation_processor()
    
    # 如果自定义处理器可用，添加到处理步骤中
    if AddBlackCamerasProcessorStep is not None:
        # 创建黑屏摄像头处理器
        black_cameras_step = AddBlackCamerasProcessorStep(
            black_cameras=['left_wrist_0_rgb', 'right_wrist_0_rgb'],
            width=640,
            height=480
        )
        
        # 创建新的处理器管道，在默认步骤后添加黑屏摄像头处理器
        new_steps = list(default_processor.steps) + [black_cameras_step]
        
        # 创建新的处理器
        processor_with_black_cameras = RobotProcessorPipeline[RobotObservation, RobotObservation](
            steps=new_steps,
            to_transition=observation_to_transition,
            to_output=transition_to_observation,
        )
        
        print("✓ 已创建带黑屏摄像头支持的观察处理器")
        return processor_with_black_cameras
    else:
        print("⚠ 警告: 无法加载黑屏摄像头处理器，使用默认处理器")
        return default_processor


def patch_lerobot_record_for_black_cameras():
    """
    为 lerobot_record 打补丁，使用带黑屏摄像头支持的观察处理器
    
    不修改源码，通过猴子补丁实现
    只替换 make_default_processors 函数，这样更安全
    """
    try:
        from lerobot.processor import factory
        
        # 保存原始函数
        original_make_default_processors = factory.make_default_processors
        
        def make_default_processors_patched():
            """包装的 make_default_processors，使用带黑屏摄像头支持的处理器"""
            return make_default_processors_with_black_cameras()
        
        # 替换函数
        factory.make_default_processors = make_default_processors_patched
        
        print("✓ 已为 make_default_processors 打补丁（使用黑屏摄像头支持，不修改源码）")
        return True
        
    except Exception as e:
        print(f"⚠ 警告: 无法为 make_default_processors 打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def make_default_processors_with_black_cameras():
    """
    创建带黑屏摄像头支持的默认处理器
    
    不修改源码，通过包装默认函数实现
    """
    from lerobot.processor.factory import (
        make_default_teleop_action_processor,
        make_default_robot_action_processor
    )
    
    teleop_action_processor = make_default_teleop_action_processor()
    robot_action_processor = make_default_robot_action_processor()
    robot_observation_processor = make_robot_observation_processor_with_black_cameras()
    
    return (teleop_action_processor, robot_action_processor, robot_observation_processor)


# 自动应用补丁（如果作为模块导入）
if __name__ != "__main__":
    # 尝试为 lerobot_record 打补丁
    try:
        # 延迟导入，确保在 lerobot_record 导入后打补丁
        import importlib
        if 'lerobot.scripts.lerobot_record' in sys.modules:
            patch_lerobot_record_for_black_cameras()
    except Exception:
        pass  # 如果失败，继续执行


if __name__ == "__main__":
    # 测试
    processor = make_robot_observation_processor_with_black_cameras()
    print("处理器创建成功:", processor)
