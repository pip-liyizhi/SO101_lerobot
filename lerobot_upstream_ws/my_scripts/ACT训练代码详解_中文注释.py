#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ACT训练代码详解 - 中文注释版

本文件是对 lerobot_train.py 的详细中文注释版本，用于理解ACT训练流程。
"""

import logging
import time
from contextlib import nullcontext
from pprint import pformat
from typing import Any

import torch
from accelerate import Accelerator
from termcolor import colored
from torch.optim import Optimizer

from lerobot.configs import parser
from lerobot.configs.train import TrainPipelineConfig
from lerobot.datasets.factory import make_dataset
from lerobot.datasets.sampler import EpisodeAwareSampler
from lerobot.datasets.utils import cycle
from lerobot.envs.factory import make_env, make_env_pre_post_processors
from lerobot.envs.utils import close_envs
from lerobot.optim.factory import make_optimizer_and_scheduler
from lerobot.policies.factory import make_policy, make_pre_post_processors
from lerobot.policies.pretrained import PreTrainedPolicy
from lerobot.rl.wandb_utils import WandBLogger
from lerobot.scripts.lerobot_eval import eval_policy_all
from lerobot.utils.logging_utils import AverageMeter, MetricsTracker
from lerobot.utils.random_utils import set_seed
from lerobot.utils.train_utils import (
    get_step_checkpoint_dir,
    get_step_identifier,
    load_training_state,
    save_checkpoint,
    update_last_checkpoint,
)
from lerobot.utils.utils import (
    format_big_number,
    has_method,
    init_logging,
)


def update_policy(
    train_metrics: MetricsTracker,
    policy: PreTrainedPolicy,
    batch: Any,
    optimizer: Optimizer,
    grad_clip_norm: float,
    accelerator: Accelerator,
    lr_scheduler=None,
    lock=None,
) -> tuple[MetricsTracker, dict]:
    """
    执行单步训练更新
    
    这是训练的核心函数，执行一个完整的训练步骤：
    1. 前向传播：计算损失
    2. 反向传播：计算梯度
    3. 梯度裁剪：防止梯度爆炸
    4. 优化器更新：更新模型参数
    5. 学习率调度：更新学习率
    
    Args:
        train_metrics: 训练指标追踪器
        policy: 策略模型（ACT）
        batch: 训练批次数据
        optimizer: 优化器（AdamW）
        grad_clip_norm: 梯度裁剪阈值
        accelerator: Accelerator实例（处理混合精度、分布式训练）
        lr_scheduler: 学习率调度器（可选）
        lock: 线程锁（多线程训练时使用）
    
    Returns:
        (更新后的指标追踪器, 输出字典)
    """
    start_time = time.perf_counter()
    policy.train()  # 设置为训练模式（启用dropout等）

    # ========== 前向传播 ==========
    # Accelerator自动处理混合精度训练
    with accelerator.autocast():
        # 前向传播：计算损失
        # policy.forward() 返回 (loss, loss_dict)
        loss, output_dict = policy.forward(batch)

    # ========== 反向传播 ==========
    # Accelerator处理反向传播（自动处理混合精度）
    accelerator.backward(loss)

    # ========== 梯度裁剪 ==========
    if grad_clip_norm > 0:
        # 裁剪梯度到指定范数
        grad_norm = accelerator.clip_grad_norm_(policy.parameters(), grad_clip_norm)
    else:
        # 不裁剪，但计算梯度范数（用于监控）
        grad_norm = torch.nn.utils.clip_grad_norm_(
            policy.parameters(), float("inf"), error_if_nonfinite=False
        )

    # ========== 优化器更新 ==========
    # 使用锁确保线程安全（如果提供）
    with lock if lock is not None else nullcontext():
        optimizer.step()  # 更新参数

    optimizer.zero_grad()  # 清零梯度

    # ========== 学习率调度 ==========
    # 每个batch更新一次学习率（而不是每个epoch）
    if lr_scheduler is not None:
        lr_scheduler.step()

    # ========== 更新策略内部缓冲区 ==========
    # 如果策略有update方法（用于更新内部状态），调用它
    if has_method(accelerator.unwrap_model(policy, keep_fp32_wrapper=True), "update"):
        accelerator.unwrap_model(policy, keep_fp32_wrapper=True).update()

    # ========== 记录指标 ==========
    train_metrics.loss = loss.item()  # 损失值
    train_metrics.grad_norm = grad_norm.item()  # 梯度范数
    train_metrics.lr = optimizer.param_groups[0]["lr"]  # 当前学习率
    train_metrics.update_s = time.perf_counter() - start_time  # 更新时间
    
    return train_metrics, output_dict


@parser.wrap()
def train(cfg: TrainPipelineConfig, accelerator: Accelerator | None = None):
    """
    ACT训练主函数
    
    这是训练流程的入口函数，负责：
    1. 初始化：配置、设备、数据集、模型
    2. 训练循环：迭代训练步骤
    3. 检查点保存：定期保存模型
    4. 评估：定期评估模型性能
    5. 完成：保存最终模型
    
    Args:
        cfg: 训练配置对象
        accelerator: Accelerator实例（如果为None，会自动创建）
    """
    cfg.validate()  # 验证配置

    # ========== 初始化Accelerator ==========
    # Accelerator用于：
    # - 混合精度训练（自动）
    # - 分布式训练（多GPU）
    # - 设备管理
    if accelerator is None:
        from accelerate.utils import DistributedDataParallelKwargs
        ddp_kwargs = DistributedDataParallelKwargs(find_unused_parameters=True)
        accelerator = Accelerator(
            step_scheduler_with_optimizer=False,
            kwargs_handlers=[ddp_kwargs]
        )

    # ========== 初始化日志 ==========
    is_main_process = accelerator.is_main_process  # 是否为主进程
    if is_main_process:
        init_logging(cfg.output_dir)  # 初始化日志系统
        logging.info("=" * 60)
        logging.info("开始ACT训练")
        logging.info("=" * 60)

    # ========== 设置随机种子 ==========
    set_seed(cfg.seed)

    # ========== 创建数据集 ==========
    if is_main_process:
        logging.info("创建数据集")
    dataset = make_dataset(cfg)  # 从配置创建数据集
    # 数据集包含：
    # - 图像观察（多个摄像头）
    # - 机器人状态
    # - 动作标签

    # ========== 创建评估环境（可选）==========
    # 如果配置了评估环境，创建它用于定期评估
    eval_env = None
    if cfg.eval_freq > 0 and cfg.env is not None:
        if is_main_process:
            logging.info("创建评估环境")
        eval_env = make_env(
            cfg.env, 
            n_envs=cfg.eval.batch_size, 
            use_async_envs=cfg.eval.use_async_envs
        )

    # ========== 创建策略模型 ==========
    if is_main_process:
        logging.info("创建策略模型")
    policy = make_policy(
        cfg=cfg.policy,
        ds_meta=dataset.meta,  # 数据集元数据（用于确定输入/输出维度）
        rename_map=cfg.rename_map,
    )
    # 这里创建的是ACTPolicy实例

    # ========== 创建处理器 ==========
    # 处理器用于：
    # - 预处理：归一化观察、设备转换等
    # - 后处理：反归一化动作等
    preprocessor, postprocessor = make_pre_post_processors(
        policy_cfg=cfg.policy,
        pretrained_path=cfg.policy.pretrained_path,
        dataset_stats=rename_stats(dataset.meta.stats, cfg.dataset.rename_map),
        preprocessor_overrides={
            "device_processor": {"device": cfg.policy.device},
            "rename_observations_processor": {"rename_map": cfg.dataset.rename_map},
        },
    )

    # ========== 创建优化器和学习率调度器 ==========
    if is_main_process:
        logging.info("创建优化器和学习率调度器")
    optimizer, lr_scheduler = make_optimizer_and_scheduler(cfg, policy)
    # 优化器通常是AdamW
    # 学习率调度器可以是cosine decay等

    # ========== 恢复训练状态（如果从检查点恢复）==========
    step = 0  # 当前训练步数
    if cfg.resume:
        # 从检查点加载训练状态
        step, optimizer, lr_scheduler = load_training_state(
            cfg.checkpoint_path, 
            optimizer, 
            lr_scheduler
        )

    # ========== 打印训练信息 ==========
    num_learnable_params = sum(p.numel() for p in policy.parameters() if p.requires_grad)
    num_total_params = sum(p.numel() for p in policy.parameters())
    
    if is_main_process:
        logging.info(f"输出目录: {cfg.output_dir}")
        logging.info(f"训练步数: {cfg.steps} ({format_big_number(cfg.steps)})")
        logging.info(f"数据集帧数: {dataset.num_frames} ({format_big_number(dataset.num_frames)})")
        logging.info(f"数据集Episode数: {dataset.num_episodes}")
        logging.info(f"有效批次大小: {cfg.batch_size} x {accelerator.num_processes} = {cfg.batch_size * accelerator.num_processes}")
        logging.info(f"可学习参数数: {num_learnable_params} ({format_big_number(num_learnable_params)})")
        logging.info(f"总参数数: {num_total_params} ({format_big_number(num_total_params)})")

    # ========== 创建数据加载器 ==========
    if hasattr(cfg.policy, "drop_n_last_frames"):
        # 如果配置了丢弃最后N帧，使用EpisodeAwareSampler
        shuffle = False
        sampler = EpisodeAwareSampler(
            dataset.meta.episodes["dataset_from_index"],
            dataset.meta.episodes["dataset_to_index"],
            episode_indices_to_use=dataset.episodes,
            drop_n_last_frames=cfg.policy.drop_n_last_frames,
            shuffle=True,
        )
    else:
        shuffle = True
        sampler = None

    # PyTorch DataLoader
    dataloader = torch.utils.data.DataLoader(
        dataset,
        num_workers=cfg.num_workers,  # 数据加载器worker数量
        batch_size=cfg.batch_size,  # 批次大小
        shuffle=shuffle and not cfg.dataset.streaming,  # 是否打乱
        sampler=sampler,  # 采样器
        pin_memory=device.type == "cuda",  # GPU时固定内存
        drop_last=False,  # 不丢弃最后一个不完整的batch
        prefetch_factor=2 if cfg.num_workers > 0 else None,  # 预取因子
    )

    # ========== 使用Accelerator准备所有组件 ==========
    accelerator.wait_for_everyone()  # 等待所有进程
    policy, optimizer, dataloader, lr_scheduler = accelerator.prepare(
        policy, optimizer, dataloader, lr_scheduler
    )
    # 这会自动处理：
    # - 模型移动到GPU
    # - 分布式训练包装
    # - 混合精度设置

    # 创建数据迭代器（循环迭代）
    dl_iter = cycle(dataloader)

    policy.train()  # 设置为训练模式

    # ========== 初始化指标追踪器 ==========
    train_metrics = {
        "loss": AverageMeter("loss", ":.3f"),  # 损失
        "grad_norm": AverageMeter("grdn", ":.3f"),  # 梯度范数
        "lr": AverageMeter("lr", ":0.1e"),  # 学习率
        "update_s": AverageMeter("updt_s", ":.3f"),  # 更新时间
        "dataloading_s": AverageMeter("data_s", ":.3f"),  # 数据加载时间
    }

    # 使用有效批次大小计算epoch（考虑分布式训练）
    effective_batch_size = cfg.batch_size * accelerator.num_processes
    train_tracker = MetricsTracker(
        effective_batch_size,
        dataset.num_frames,
        dataset.num_episodes,
        train_metrics,
        initial_step=step,
        accelerator=accelerator,
    )

    if is_main_process:
        logging.info("开始离线训练（固定数据集）")

    # ========== 主训练循环 ==========
    for _ in range(step, cfg.steps):
        start_time = time.perf_counter()
        
        # 1. 从数据加载器获取一个batch
        batch = next(dl_iter)
        
        # 2. 预处理batch（归一化、设备转换等）
        batch = preprocessor(batch)
        
        # 记录数据加载时间
        train_tracker.dataloading_s = time.perf_counter() - start_time

        # 3. 执行训练步骤（前向、反向、更新）
        train_tracker, output_dict = update_policy(
            train_tracker,
            policy,
            batch,
            optimizer,
            cfg.optimizer.grad_clip_norm,
            accelerator=accelerator,
            lr_scheduler=lr_scheduler,
        )

        # 4. 更新步数
        step += 1
        train_tracker.step()
        
        # 5. 记录日志（定期）
        is_log_step = cfg.log_freq > 0 and step % cfg.log_freq == 0 and is_main_process
        if is_log_step:
            train_tracker.log(step)

        # 6. 保存检查点（定期）
        is_checkpoint_step = (
            cfg.save_checkpoint
            and cfg.save_freq > 0
            and step % cfg.save_freq == 0
            and is_main_process
        )
        if is_checkpoint_step:
            checkpoint_dir = get_step_checkpoint_dir(cfg.output_dir, cfg.steps, step)
            save_checkpoint(
                checkpoint_dir,
                step,
                policy,
                optimizer,
                lr_scheduler,
                preprocessor,
                postprocessor,
                cfg,
            )
            update_last_checkpoint(cfg.output_dir, checkpoint_dir)

        # 7. 评估（定期）
        is_eval_step = cfg.eval_freq > 0 and step % cfg.eval_freq == 0
        if is_eval_step and eval_env is not None:
            eval_policy_all(
                policy,
                eval_env,
                cfg.eval,
                preprocessor,
                postprocessor,
                step,
                accelerator=accelerator,
            )

    # ========== 训练完成 ==========
    if is_main_process:
        logging.info("训练完成！")
        
        # 保存最终检查点
        if cfg.save_checkpoint:
            checkpoint_dir = get_step_checkpoint_dir(cfg.output_dir, cfg.steps, step)
            save_checkpoint(
                checkpoint_dir,
                step,
                policy,
                optimizer,
                lr_scheduler,
                preprocessor,
                postprocessor,
                cfg,
            )
            update_last_checkpoint(cfg.output_dir, checkpoint_dir)
        
        # 如果配置了，上传到Hugging Face Hub
        if cfg.policy.push_to_hub:
            policy.push_to_hub(cfg.policy.repo_id)
        
        # 关闭评估环境
        if eval_env is not None:
            close_envs(eval_env)
