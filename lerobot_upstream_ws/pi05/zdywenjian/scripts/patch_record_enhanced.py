#!/usr/bin/env python3
"""
为 lerobot-record 添加 Enter 键支持和回合数显示（不修改源码）
通过猴子补丁实现
"""

import logging
import sys
from functools import wraps

logger = logging.getLogger(__name__)

# 全局变量：跟踪当前数据采集阶段（用于显示状态）
_current_phase = {"phase": None, "episode": 0, "total": 0}
# 是否启用“手动阶段控制”（按键决定开始/结束）
_manual_phase_control = True


def patch_keyboard_listener():
    """扩展键盘监听器，添加 Enter 键支持"""
    try:
        from lerobot.utils.control_utils import init_keyboard_listener as original_init_keyboard_listener
        
        def enhanced_init_keyboard_listener():
            """增强的键盘监听器，支持 Enter 键"""
            # 如果已经在 headless 模式，直接调用原始函数
            from lerobot.utils.control_utils import is_headless
            if is_headless():
                return original_init_keyboard_listener()
            
            # 创建事件字典
            from pynput import keyboard
            events = {}
            events["exit_early"] = False
            events["rerecord_episode"] = False
            events["stop_recording"] = False
            
            def enhanced_on_press(key):
                """增强的按键处理，添加 Enter 键支持"""
                try:
                    # 处理 Enter 键（等同于右箭头键）
                    # pynput 中 Enter 键可能是 Key.enter 或字符 '\r'
                    is_enter = False
                    if key == keyboard.Key.enter:
                        is_enter = True
                    elif hasattr(key, 'char') and key.char == '\r':
                        is_enter = True
                    elif hasattr(key, 'char') and key.char == '\n':
                        is_enter = True
                    
                    if is_enter:
                        # 根据当前阶段显示不同的提示
                        phase = _current_phase.get("phase")
                        episode = _current_phase.get("episode", 0)
                        if phase == "recording_wait":
                            print(f"\n[Enter 键] 开始重新录制第 {episode} 回合...")
                        elif phase == "recording":
                            print(f"\n[Enter 键] 结束第 {episode} 回合录制，进入场景恢复...")
                        elif phase == "resetting":
                            print(f"\n[Enter 键] 结束第 {episode} 回合场景恢复，进入下一回合录制...")
                        else:
                            print("\n[Enter 键] 切换当前环节...")
                        events["exit_early"] = True
                    # 保留原有的按键处理
                    elif key == keyboard.Key.right:
                        phase = _current_phase.get("phase")
                        episode = _current_phase.get("episode", 0)
                        if phase == "recording_wait":
                            print(f"\n[右箭头] 开始重新录制第 {episode} 回合...")
                        elif phase == "recording":
                            print(f"\n[右箭头] 结束第 {episode} 回合录制，进入场景恢复...")
                        elif phase == "resetting":
                            print(f"\n[右箭头] 结束第 {episode} 回合场景恢复，进入下一回合录制...")
                        else:
                            print("\n[右箭头] 切换当前环节...")
                        events["exit_early"] = True
                    elif key == keyboard.Key.left:
                        print("\n[左箭头] 取消当前回合，重新录制...")
                        events["rerecord_episode"] = True
                        events["exit_early"] = True
                    elif key == keyboard.Key.esc:
                        print("\n[ESC] 停止数据采集...")
                        events["stop_recording"] = True
                        events["exit_early"] = True
                except Exception as e:
                    logger.error(f"处理按键时出错: {e}")
            
            # 创建新的监听器，使用增强的 on_press
            listener = keyboard.Listener(on_press=enhanced_on_press)
            listener.start()
            
            return listener, events
        
        # 替换原始函数
        import lerobot.utils.control_utils as control_utils
        control_utils.init_keyboard_listener = enhanced_init_keyboard_listener
        
        logger.info("✓ 已为键盘监听器添加 Enter 键支持（不修改源码）")
        return True
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


def patch_record_function():
    """增强 record 函数，添加回合数显示"""
    try:
        from lerobot.scripts.lerobot_record import record as original_record, RecordConfig
        from lerobot.configs import parser
        
        # 获取原始函数的内部实现（绕过装饰器）
        # @parser.wrap() 装饰器会包装函数，我们需要获取原始函数
        if hasattr(original_record, '__wrapped__'):
            # 函数被装饰器包装，获取原始函数
            unwrapped_original = original_record.__wrapped__
        else:
            # 函数没有被包装，直接使用
            unwrapped_original = original_record
        
        @parser.wrap()  # 保持装饰器，确保命令行参数解析正常工作
        def enhanced_record(cfg: RecordConfig):
            """增强的 record 函数，显示回合数"""
            # 在开始前显示总回合数
            print(f"\n{'='*70}")
            print(f"📹 数据采集开始")
            print(f"总回合数: {cfg.dataset.num_episodes}")
            print(f"每回合时长: {cfg.dataset.episode_time_s} 秒")
            print(f"重置时间: {cfg.dataset.reset_time_s} 秒")
            print(f"{'='*70}\n")
            
            # 使用闭包跟踪当前回合数
            recorded_episodes = [0]  # 使用列表以便在闭包中修改
            total_episodes = cfg.dataset.num_episodes
            
            # 更新全局状态
            _current_phase["total"] = total_episodes
            
            # 包装 log_say 函数以显示回合数（必须在 save_episode 之前）
            from lerobot.scripts.lerobot_record import log_say as original_log_say
            
            def enhanced_log_say(message, play_sounds=False, blocking=False):
                """增强的 log_say，显示详细的状态信息"""
                message_str = str(message)
                current = recorded_episodes[0]  # 当前回合数（从0开始）
                episode_num = current + 1

                # 检测是否是录制回合的消息
                if "Recording episode" in message_str:
                    _current_phase["phase"] = "recording"
                    _current_phase["episode"] = episode_num
                    print(f"\n{'='*70}")
                    print(f"📹 正在第 {episode_num}/{total_episodes} 回合的数据采集录制")
                    print(f"{'='*70}")
                    print("💡 提示：按 Enter 键或 →（右箭头）结束场景恢复并进入录制")
                    print(f"{'='*70}\n")
                # 检测是否是场景恢复的消息
                elif "Reset the environment" in message_str:
                    _current_phase["phase"] = "resetting"
                    _current_phase["episode"] = episode_num
                    print(f"\n{'='*70}")
                    print(f"🔄 正在第 {episode_num}/{total_episodes} 回合的场景恢复时间（不录制）")
                    print(f"{'='*70}")
                    print("💡 提示：按 Enter 键或 →（右箭头）可提前结束本环节")
                    print(f"{'='*70}\n")
                elif "Re-record episode" in message_str:
                    _current_phase["phase"] = "recording_wait"
                    _current_phase["episode"] = episode_num
                    print(f"\n{'='*70}")
                    print(f"🔄 重新录制第 {episode_num}/{total_episodes} 回合")
                    print(f"{'='*70}")
                    print("💡 提示：按 Enter 键或 →（右箭头）开始重新录制本环节")
                    print(f"{'='*70}\n")

                # 调用原始函数
                return original_log_say(message, play_sounds, blocking)
            
            # 临时替换 log_say
            import lerobot.scripts.lerobot_record as record_module
            original_log_say_backup = record_module.log_say
            record_module.log_say = enhanced_log_say
            
            # 包装 dataset.save_episode 以更新回合数
            original_save_episode = None
            try:
                from lerobot.datasets.lerobot_dataset import LeRobotDataset
                original_save_episode = LeRobotDataset.save_episode
                
                def enhanced_save_episode(self):
                    """增强的 save_episode，更新回合数"""
                    result = original_save_episode(self)
                    recorded_episodes[0] += 1
                    current = recorded_episodes[0]
                    total = total_episodes
                    print(f"\n{'='*70}")
                    print(f"✓ 第 {current}/{total} 回合录制完成并已保存")
                    if current < total:
                        print(f"准备开始第 {current + 1}/{total} 回合...")
                    else:
                        print(f"🎉 所有回合录制完成！")
                    print(f"{'='*70}\n")
                    return result
                
                LeRobotDataset.save_episode = enhanced_save_episode
            except Exception as e:
                logger.warning(f"无法包装 save_episode: {e}")
            
            try:
                # 在创建数据集之前，检查数据集目录是否已存在
                # 如果存在，删除它（推理/评估时通常每次都是新的）
                from pathlib import Path
                from lerobot.utils.constants import HF_LEROBOT_HOME
                
                dataset_root = Path(cfg.dataset.root) if cfg.dataset.root else HF_LEROBOT_HOME / cfg.dataset.repo_id
                if dataset_root.exists():
                    logger.warning(f"数据集目录已存在: {dataset_root}")
                    logger.warning(f"   将删除旧目录以创建新的数据集（推理/评估模式）")
                    import shutil
                    try:
                        shutil.rmtree(dataset_root)
                        logger.info(f"✓ 已删除旧数据集目录: {dataset_root}")
                    except Exception as e:
                        logger.error(f"无法删除旧数据集目录: {e}")
                        raise
                
                # 在创建数据集之前，先连接机器人以检测失败的摄像头
                # 然后从配置中移除失败的摄像头，确保数据集特征匹配
                # 使用与 lerobot_record.py 相同的导入方式
                from lerobot.robots import (
                    make_robot_from_config,
                )
                temp_robot = make_robot_from_config(cfg.robot)
                
                # 尝试连接（这会移除失败的摄像头）
                failed_cameras = set()
                try:
                    temp_robot.connect()
                    # 从配置中同步移除失败的摄像头
                    failed_cameras = set(cfg.robot.cameras.keys()) - set(temp_robot.cameras.keys())
                    if failed_cameras:
                        logger.warning(f"在创建数据集前检测到失败的摄像头: {', '.join(failed_cameras)}")
                        logger.warning(f"   将从配置中移除这些摄像头，确保数据集特征匹配")
                        # 从配置中移除失败的摄像头
                        for cam_name in failed_cameras:
                            if cam_name in cfg.robot.cameras:
                                del cfg.robot.cameras[cam_name]
                    temp_robot.disconnect()
                except Exception as e:
                    logger.warning(f"预连接机器人时出错，将使用原始逻辑: {e}")
                
                # 包装 predict_action 以在推理时动态调整策略配置
                from lerobot.utils.control_utils import predict_action as original_predict_action
                
                # 使用全局变量跟踪是否已修复策略配置
                _policy_fixed = {}
                
                def enhanced_predict_action(observation, policy, device, preprocessor, postprocessor, use_amp=False, task=None, robot_type=None):
                    """增强的 predict_action，在推理前动态调整策略配置以匹配实际观察"""
                    if policy is not None and hasattr(policy, 'config'):
                        policy_id = id(policy)
                        
                        # 只在第一次调用时修复配置
                        if policy_id not in _policy_fixed:
                            if hasattr(policy.config, 'image_features') and policy.config.image_features:
                                # 检查观察中实际存在的图像特征
                                actual_image_features = set()
                                if isinstance(observation, dict):
                                    for key in observation.keys():
                                        if key.startswith("observation.images."):
                                            actual_image_features.add(key)
                                
                                # 找出策略期望但观察中缺失的特征
                                expected_features = set(policy.config.image_features)
                                missing_features = expected_features - actual_image_features
                                
                                if missing_features:
                                    logger.warning(f"策略期望的图像特征缺失: {', '.join(missing_features)}")
                                    logger.warning(f"   将从策略配置中移除这些特征以匹配实际观察")
                                    
                                    # 更新策略配置的 image_features
                                    policy.config.image_features = [
                                        feat for feat in policy.config.image_features
                                        if feat in actual_image_features
                                    ]
                                    logger.info(f"   更新后的 image_features: {policy.config.image_features}")
                                    
                                    # 同时从 input_features 中移除（如果存在）
                                    if hasattr(policy.config, 'input_features'):
                                        for feat_key in list(missing_features):
                                            if feat_key in policy.config.input_features:
                                                del policy.config.input_features[feat_key]
                                                logger.debug(f"   已从 input_features 中移除: {feat_key}")
                                
                                _policy_fixed[policy_id] = True
                    
                    # 调用原始函数
                    return original_predict_action(observation, policy, device, preprocessor, postprocessor, use_amp, task, robot_type)
                
                # 临时替换 predict_action
                import lerobot.utils.control_utils as control_utils_module
                original_predict_action_backup = control_utils_module.predict_action
                control_utils_module.predict_action = enhanced_predict_action
                
                try:
                    # 调用原始 record 函数
                    result = unwrapped_original(cfg)
                finally:
                    # 恢复原始函数
                    control_utils_module.predict_action = original_predict_action_backup
                    _policy_fixed.clear()  # 清理跟踪
                
                # 恢复原始函数
                record_module.log_say = original_log_say_backup
                if original_save_episode is not None:
                    try:
                        LeRobotDataset.save_episode = original_save_episode
                    except:
                        pass
                
                return result
            except Exception as e:
                # 确保恢复原始函数
                record_module.log_say = original_log_say_backup
                if original_save_episode is not None:
                    try:
                        LeRobotDataset.save_episode = original_save_episode
                    except:
                        pass
                raise
        
        # 替换原始函数（保持装饰器功能）
        import lerobot.scripts.lerobot_record as record_module
        record_module.record = enhanced_record
        
        logger.info("✓ 已为 record 函数添加回合数显示（不修改源码）")
        return True
    except Exception as e:
        logger.error(f"无法打补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


# 全局标志，确保补丁只应用一次
_patches_applied = False

def patch_camera_connect():
    """补丁：让摄像头连接失败时跳过，而不是直接退出"""
    try:
        from lerobot.robots.so101_follower.so101_follower import SO101Follower
        
        original_connect = SO101Follower.connect
        
        def enhanced_connect(self, calibrate: bool = True):
            """增强的 connect，跳过连接失败的摄像头"""
            # 检查是否已连接
            if self.is_connected:
                from lerobot.utils.device_utils import DeviceAlreadyConnectedError
                raise DeviceAlreadyConnectedError(f"{self} already connected")
            
            # 连接总线
            self.bus.connect()
            
            # 校准（如果需要）
            if not self.is_calibrated and calibrate:
                logger.info(
                    "Mismatch between calibration values in the motor and the calibration file or no calibration file found"
                )
                self.calibrate()
            
            # 尝试连接每个摄像头，失败时跳过
            failed_cameras = []
            cameras_to_remove = []
            for cam_name, cam in self.cameras.items():
                try:
                    cam.connect()
                    logger.info(f"✓ 摄像头 {cam_name} ({cam}) 连接成功")
                except Exception as e:
                    logger.warning(f"⚠ 摄像头 {cam_name} ({cam}) 连接失败: {e}")
                    logger.warning(f"   将跳过此摄像头，继续使用其他摄像头")
                    failed_cameras.append(cam_name)
                    cameras_to_remove.append(cam_name)
            
            # 从摄像头字典中移除失败的摄像头
            for cam_name in cameras_to_remove:
                if cam_name in self.cameras:
                    del self.cameras[cam_name]
            
            # 同时从配置中移除失败的摄像头（如果配置存在）
            # 这确保数据集特征创建时不会包含失败的摄像头
            if hasattr(self, '_config') and self._config is not None:
                if hasattr(self._config, 'cameras') and self._config.cameras is not None:
                    for cam_name in cameras_to_remove:
                        if cam_name in self._config.cameras:
                            del self._config.cameras[cam_name]
            
            if failed_cameras:
                logger.warning(f"已跳过 {len(failed_cameras)} 个摄像头: {', '.join(failed_cameras)}")
                logger.warning(f"   数据集将只包含成功连接的摄像头")
            
            self.configure()
            logger.info(f"{self} connected.")
        
        SO101Follower.connect = enhanced_connect
        logger.info("✓ 已为摄像头连接添加容错处理（失败时跳过）")
        return True
    except Exception as e:
        logger.warning(f"无法为摄像头连接添加补丁: {e}")
        import traceback
        traceback.print_exc()
        return False


# 手动阶段控制：录制/恢复阶段不自动结束，等待按键
def patch_record_loop_manual_control():
    """补丁：手动控制每个阶段的开始与结束"""
    try:
        from lerobot.scripts import lerobot_record
        import time
        import os
        from serial import SerialException

        original_record_loop = lerobot_record.record_loop

        def enhanced_record_loop(*args, **kwargs):
            """增强的 record_loop：按键开始/结束阶段"""
            if not _manual_phase_control:
                return original_record_loop(*args, **kwargs)

            # 读取参数
            dataset = kwargs.get("dataset", None)
            events = kwargs.get("events")
            control_time_s = kwargs.get("control_time_s")

            # 防御：如果没有事件字典，直接调用原始逻辑
            if events is None:
                return original_record_loop(*args, **kwargs)

            # 仅在“重新录制”时需要等待按键开始
            if dataset is not None and _current_phase.get("phase") == "recording_wait":
                episode_num = _current_phase.get("episode", 0)
                total = _current_phase.get("total", 0)

                # 等待按键开始重新录制
                while not events.get("exit_early", False) and not events.get("stop_recording", False):
                    time.sleep(0.05)
                events["exit_early"] = False
                _current_phase["phase"] = "recording"

                print(f"\n{'='*70}")
                print(f"📹 正在第 {episode_num}/{total} 回合的数据采集录制")
                print(f"{'='*70}")
                print("💡 提示：按 Enter 键或 →（右箭头）可提前结束本环节")
                print(f"{'='*70}\n")

            # 不自动结束：将时长设置为极大值
            if _manual_phase_control:
                kwargs["control_time_s"] = 10**9
            else:
                kwargs["control_time_s"] = control_time_s

            def wait_and_recover(err: Exception) -> None:
                print("\n==========================================")
                print("⚠ 检测到通讯异常，已暂停录制")
                print(f"错误信息: {err}")
                print("请检查硬件连接（线缆/供电/端口）")
                print("修复后按 Enter 或 → 继续系统检测")
                print("==========================================\n")

                while True:
                    events["exit_early"] = False
                    while not events.get("exit_early", False) and not events.get("stop_recording", False):
                        time.sleep(0.05)
                    events["exit_early"] = False
                    if events.get("stop_recording", False):
                        raise err

                    print("\n正在进行系统检测...")
                    ok = True
                    teleop = kwargs.get("teleop")
                    # 检查端口是否存在
                    if teleop is not None and hasattr(teleop, "port"):
                        port = teleop.port
                        if port and not os.path.exists(port):
                            ok = False
                            print(f"❌ 端口不存在: {port}")
                    # 尝试重连 teleop
                    if teleop is not None:
                        try:
                            if isinstance(teleop, list):
                                for t in teleop:
                                    try:
                                        t.disconnect()
                                    except Exception:
                                        pass
                                    t.connect()
                            else:
                                try:
                                    teleop.disconnect()
                                except Exception:
                                    pass
                                teleop.connect()
                        except Exception as reconnect_err:
                            ok = False
                            print(f"❌ 重连失败: {reconnect_err}")

                    if ok:
                        print("✅ 系统检测通过，继续采集\n")
                        return
                    print("⚠ 系统检测未通过，请修复后再次按 Enter 继续\n")

            try:
                return original_record_loop(*args, **kwargs)
            except (ConnectionError, SerialException) as err:
                wait_and_recover(err)
                return original_record_loop(*args, **kwargs)

        lerobot_record.record_loop = enhanced_record_loop
        logger.info("✓ 已启用手动阶段控制（按键开始/结束）")
        return True
    except Exception as e:
        logger.warning(f"无法启用手动阶段控制: {e}")
        import traceback
        traceback.print_exc()
        return False


def apply_patches():
    """应用所有补丁"""
    global _patches_applied
    if _patches_applied:
        return True  # 已经应用过，直接返回
    _patches_applied = True
    success1 = patch_keyboard_listener()
    success2 = patch_record_function()
    success3 = patch_camera_connect()
    success4 = patch_record_loop_manual_control()
    return success1 and success2 and success3 and success4

if __name__ == "__main__":
    success = apply_patches()
    if success:
        print("✓ 数据采集增强补丁已应用")
    else:
        sys.exit(1)
