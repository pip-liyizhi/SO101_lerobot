#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ACT推理代码详解 - 中文注释版

本文件是对 lerobot_record.py 和 control_utils.py 的详细中文注释版本，
用于理解ACT推理流程。
"""

import logging
import time
from contextlib import nullcontext
from copy import copy
from functools import cache
from typing import Any

import numpy as np
import torch
from deepdiff import DeepDiff

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.utils import DEFAULT_FEATURES
from lerobot.policies.pretrained import PreTrainedPolicy
from lerobot.policies.utils import prepare_observation_for_inference
from lerobot.processor import PolicyAction, PolicyProcessorPipeline
from lerobot.robots import Robot


def predict_action(
    observation: dict[str, np.ndarray],
    policy: PreTrainedPolicy,
    device: torch.device,
    preprocessor: PolicyProcessorPipeline[dict[str, Any], dict[str, Any]],
    postprocessor: PolicyProcessorPipeline[PolicyAction, PolicyAction],
    use_amp: bool,
    task: str | None = None,
    robot_type: str | None = None,
):
    """
    执行单步推理：从观察预测动作
    
    这是推理的核心函数，执行完整的推理流程：
    1. 准备观察：转换为PyTorch格式
    2. 预处理：归一化、设备转换等
    3. 模型推理：调用policy.select_action()
    4. 后处理：反归一化、格式转换
    5. 返回动作
    
    Args:
        observation: 观察字典（NumPy数组格式）
            - observation.images.*: 图像数组 (H, W, C) uint8
            - observation.state: 状态数组 (state_dim,) float32
        policy: ACT策略模型
        device: 计算设备（cuda/cpu）
        preprocessor: 预处理管道
        postprocessor: 后处理管道
        use_amp: 是否使用混合精度
        task: 任务描述（可选）
        robot_type: 机器人类型（可选）
    
    Returns:
        预测的动作（PyTorch张量）
    """
    observation = copy(observation)  # 拷贝观察，避免修改原始数据
    
    # ========== 推理模式（不需要梯度）==========
    with (
        torch.inference_mode(),  # 禁用梯度计算
        torch.autocast(device_type=device.type) if device.type == "cuda" and use_amp else nullcontext(),  # 混合精度
    ):
        # ========== 步骤1：准备观察 ==========
        # 转换为PyTorch格式：
        # - 图像：转换为 (1, C, H, W) float32 [0,1]
        # - 状态：转换为 (1, state_dim) float32
        # 添加batch维度
        observation = prepare_observation_for_inference(observation, device, task, robot_type)
        
        # ========== 步骤2：预处理 ==========
        # 执行预处理管道：
        # - 归一化观察（使用数据集统计信息）
        # - 重命名观察键（如果需要）
        # - 设备转换（移动到GPU/CPU）
        observation = preprocessor(observation)

        # ========== 步骤3：模型推理 ==========
        # 调用策略模型预测动作
        # policy.select_action() 内部会：
        # 1. 调用 predict_action_chunk() 预测动作块
        # 2. 管理动作队列
        # 3. 返回单个动作
        action = policy.select_action(observation)

        # ========== 步骤4：后处理 ==========
        # 执行后处理管道：
        # - 反归一化动作（恢复到原始范围）
        # - 设备转换（移回CPU）
        action = postprocessor(action)

    return action


def record_loop(
    robot: Robot,
    events: dict,
    fps: int,
    teleop_action_processor,
    robot_action_processor,
    robot_observation_processor,
    teleop=None,
    policy: PreTrainedPolicy | None = None,
    preprocessor=None,
    postprocessor=None,
    dataset: LeRobotDataset | None = None,
    single_task: str | None = None,
    control_time_s: float = 60.0,
):
    """
    推理/记录循环
    
    这是推理的主循环，不断执行：
    1. 获取机器人观察
    2. 预测动作（如果有策略）
    3. 发送动作到机器人
    4. 保存数据（如果记录）
    
    Args:
        robot: 机器人对象
        events: 事件字典（键盘事件等）
        fps: 控制频率（帧每秒）
        teleop_action_processor: 遥操作动作处理器
        robot_action_processor: 机器人动作处理器
        robot_observation_processor: 机器人观察处理器
        teleop: 遥操作设备（可选）
        policy: ACT策略模型（可选，用于推理）
        preprocessor: 预处理管道（推理时使用）
        postprocessor: 后处理管道（推理时使用）
        dataset: 数据集对象（记录时使用）
        single_task: 任务描述（可选）
        control_time_s: 控制时长（秒）
    """
    # 重置策略状态（如果有）
    if policy is not None and preprocessor is not None and postprocessor is not None:
        policy.reset()
        preprocessor.reset()
        postprocessor.reset()

    timestamp = 0  # 当前时间戳
    start_episode_t = time.perf_counter()  # Episode开始时间
    
    # ========== 主循环 ==========
    while timestamp < control_time_s:
        start_loop_t = time.perf_counter()  # 循环开始时间

        # 检查是否提前退出
        if events["exit_early"]:
            events["exit_early"] = False
            break

        # ========== 步骤1：获取机器人观察 ==========
        # 从机器人硬件获取当前观察
        obs = robot.get_observation()
        # 返回字典：
        # - observation.images.*: 图像
        # - observation.state: 机器人状态（关节角度等）

        # ========== 步骤2：处理观察 ==========
        # 应用观察处理管道（默认是恒等变换）
        obs_processed = robot_observation_processor(obs)

        # ========== 步骤3：构建数据集帧（如果记录）==========
        if policy is not None or dataset is not None:
            observation_frame = build_dataset_frame(
                dataset.features, 
                obs_processed, 
                prefix=OBS_STR
            )

        # ========== 步骤4：获取动作 ==========
        if policy is not None and preprocessor is not None and postprocessor is not None:
            # ========== 使用策略模型推理 ==========
            action_values = predict_action(
                observation=observation_frame,
                policy=policy,
                device=get_safe_torch_device(policy.config.device),
                preprocessor=preprocessor,
                postprocessor=postprocessor,
                use_amp=policy.config.use_amp,
                task=single_task,
                robot_type=robot.robot_type,
            )
            # action_values 是模型预测的动作

            # 转换为机器人动作格式
            act_processed_policy: RobotAction = make_robot_action(
                action_values, 
                dataset.features
            )

        elif policy is None and isinstance(teleop, Teleoperator):
            # ========== 使用遥操作设备 ==========
            act = teleop.get_action()
            act_processed_teleop = teleop_action_processor((act, obs))

        # ========== 步骤5：处理动作 ==========
        if policy is not None and act_processed_policy is not None:
            action_values = act_processed_policy
            robot_action_to_send = robot_action_processor((act_processed_policy, obs))
        else:
            action_values = act_processed_teleop
            robot_action_to_send = robot_action_processor((act_processed_teleop, obs))

        # ========== 步骤6：发送动作到机器人 ==========
        robot.send_action(robot_action_to_send)

        # ========== 步骤7：保存数据（如果记录）==========
        if dataset is not None:
            # 构建数据帧
            frame = {
                **observation_frame,
                **{ACTION: action_values},
            }
            # 添加到数据集
            dataset.append_frame(frame)

        # ========== 步骤8：控制频率 ==========
        # 确保循环以指定频率运行
        elapsed = time.perf_counter() - start_loop_t
        sleep_time = (1.0 / fps) - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)
        
        timestamp += 1.0 / fps  # 更新时间戳


def record(cfg: RecordConfig):
    """
    记录/推理主函数
    
    这是推理流程的入口函数，负责：
    1. 创建机器人连接
    2. 加载策略模型（如果推理）
    3. 创建数据集（如果记录）
    4. 启动推理循环
    
    Args:
        cfg: 记录配置对象
    """
    # ========== 创建机器人 ==========
    robot = make_robot_from_config(cfg.robot)
    # 机器人对象提供：
    # - get_observation(): 获取观察
    # - send_action(): 发送动作
    # - connect(): 连接硬件
    # - disconnect(): 断开连接

    # ========== 创建遥操作设备（可选）==========
    teleop = make_teleoperator_from_config(cfg.teleop) if cfg.teleop is not None else None

    # ========== 创建处理器 ==========
    teleop_action_processor, robot_action_processor, robot_observation_processor = make_default_processors()

    # ========== 创建数据集特征 ==========
    dataset_features = combine_feature_dicts(
        aggregate_pipeline_dataset_features(
            pipeline=teleop_action_processor,
            initial_features=create_initial_features(action=robot.action_features),
            use_videos=cfg.dataset.video,
        ),
        aggregate_pipeline_dataset_features(
            pipeline=robot_observation_processor,
            initial_features=create_initial_features(observation=robot.observation_features),
            use_videos=cfg.dataset.video,
        ),
    )

    # ========== 创建或加载数据集 ==========
    if cfg.resume:
        # 恢复现有数据集（追加数据）
        dataset = LeRobotDataset(
            cfg.dataset.repo_id,
            root=cfg.dataset.root,
            batch_encoding_size=cfg.dataset.video_encoding_batch_size,
        )
        # 启动图像写入器（如果使用视频）
        if hasattr(robot, "cameras") and len(robot.cameras) > 0:
            dataset.start_image_writer(
                num_processes=cfg.dataset.num_image_writer_processes,
                num_threads=cfg.dataset.num_image_writer_threads_per_camera * len(robot.cameras),
            )
    else:
        # 创建新数据集
        dataset = LeRobotDataset.create(
            cfg.dataset.repo_id,
            cfg.dataset.fps,
            root=cfg.dataset.root,
            robot_type=robot.name,
            features=dataset_features,
            use_videos=cfg.dataset.video,
            image_writer_processes=cfg.dataset.num_image_writer_processes,
            image_writer_threads=cfg.dataset.num_image_writer_threads_per_camera * len(robot.cameras),
            batch_encoding_size=cfg.dataset.video_encoding_batch_size,
        )

    # ========== 加载策略模型（如果推理）==========
    policy = None if cfg.policy is None else make_policy(cfg.policy, ds_meta=dataset.meta)
    preprocessor = None
    postprocessor = None
    if cfg.policy is not None:
        # 创建预处理和后处理管道
        preprocessor, postprocessor = make_pre_post_processors(
            policy_cfg=cfg.policy,
            pretrained_path=cfg.policy.pretrained_path,
            dataset_stats=rename_stats(dataset.meta.stats, cfg.dataset.rename_map),
            preprocessor_overrides={
                "device_processor": {"device": cfg.policy.device},
                "rename_observations_processor": {"rename_map": cfg.dataset.rename_map},
            },
        )

    # ========== 连接机器人 ==========
    robot.connect()
    if teleop is not None:
        teleop.connect()

    # ========== 初始化键盘监听器 ==========
    listener, events = init_keyboard_listener()
    # 监听：
    # - 右箭头：提前退出
    # - 左箭头：重新录制
    # - ESC：停止录制

    # ========== 视频编码管理器 ==========
    with VideoEncodingManager(dataset):
        recorded_episodes = 0
        
        # ========== Episode循环 ==========
        while recorded_episodes < cfg.dataset.num_episodes and not events["stop_recording"]:
            log_say(f"Recording episode {dataset.num_episodes}", cfg.play_sounds)
            
            # ========== 执行推理/记录循环 ==========
            record_loop(
                robot=robot,
                events=events,
                fps=cfg.dataset.fps,
                teleop_action_processor=teleop_action_processor,
                robot_action_processor=robot_action_processor,
                robot_observation_processor=robot_observation_processor,
                teleop=teleop,
                policy=policy,
                preprocessor=preprocessor,
                postprocessor=postprocessor,
                dataset=dataset,
                single_task=cfg.dataset.single_task,
                control_time_s=cfg.dataset.episode_time_s,
            )
            
            # ========== 保存Episode ==========
            dataset.save_episode()
            recorded_episodes += 1

    # ========== 清理 ==========
    if listener is not None:
        listener.stop()
    robot.disconnect()
    if teleop is not None:
        teleop.disconnect()
