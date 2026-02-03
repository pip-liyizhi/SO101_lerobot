#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ACT (Action Chunking Transformer) 模型代码详解 - 中文注释版

本文件是对原始 modeling_act.py 的详细中文注释版本，用于理解ACT模型的实现细节。

参考论文: Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware
论文链接: https://huggingface.co/papers/2304.13705
原始代码: https://github.com/tonyzhaozh/act
"""

import math
from collections import deque
from collections.abc import Callable
from itertools import chain

import einops
import numpy as np
import torch
import torch.nn.functional as F
import torchvision
from torch import Tensor, nn
from torchvision.models._utils import IntermediateLayerGetter
from torchvision.ops.misc import FrozenBatchNorm2d

from lerobot.policies.act.configuration_act import ACTConfig
from lerobot.policies.pretrained import PreTrainedPolicy
from lerobot.utils.constants import ACTION, OBS_ENV_STATE, OBS_IMAGES, OBS_STATE


class ACTPolicy(PreTrainedPolicy):
    """
    ACT策略主类 - 封装了ACT模型和推理逻辑
    
    这是ACT策略的顶层接口，负责：
    1. 管理模型的生命周期（初始化、重置）
    2. 提供训练接口（forward方法）
    3. 提供推理接口（select_action方法）
    4. 管理动作队列（用于动作块预测）
    
    继承自PreTrainedPolicy，提供了模型保存/加载等基础功能。
    """

    config_class = ACTConfig  # 配置类
    name = "act"  # 策略名称

    def __init__(self, config: ACTConfig):
        """
        初始化ACT策略
        
        Args:
            config: ACT配置对象，包含所有模型超参数
        """
        super().__init__(config)  # 调用父类初始化
        config.validate_features()  # 验证输入/输出特征配置
        self.config = config

        # 创建核心ACT模型（神经网络）
        self.model = ACT(config)

        # 如果启用了时间集成（temporal ensemble），创建集成器
        # 时间集成可以对多个时间步的预测进行平滑，提高稳定性
        if config.temporal_ensemble_coeff is not None:
            self.temporal_ensembler = ACTTemporalEnsembler(
                config.temporal_ensemble_coeff, 
                config.chunk_size
            )

        # 重置策略状态（初始化动作队列等）
        self.reset()

    def get_optim_params(self) -> dict:
        """
        获取优化器参数组
        
        将模型参数分为两组：
        1. 非backbone参数：使用正常学习率
        2. backbone参数（视觉编码器）：使用backbone学习率（通常更小）
        
        这样做是因为视觉编码器通常是预训练的，需要更小的学习率进行微调。
        
        Returns:
            优化器参数组列表
        """
        return [
            {
                # 第一组：除了backbone之外的所有参数
                "params": [
                    p
                    for n, p in self.named_parameters()
                    if not n.startswith("model.backbone") and p.requires_grad
                ]
            },
            {
                # 第二组：backbone参数，使用不同的学习率
                "params": [
                    p
                    for n, p in self.named_parameters()
                    if n.startswith("model.backbone") and p.requires_grad
                ],
                "lr": self.config.optimizer_lr_backbone,  # backbone学习率
            },
        ]

    def reset(self):
        """
        重置策略状态
        
        在环境重置时调用，用于：
        1. 清空动作队列
        2. 重置时间集成器（如果启用）
        
        这确保每个新episode开始时，策略状态是干净的。
        """
        if self.config.temporal_ensemble_coeff is not None:
            # 如果使用时间集成，重置集成器
            self.temporal_ensembler.reset()
        else:
            # 否则，初始化动作队列
            # 队列最大长度为n_action_steps（动作块大小）
            self._action_queue = deque([], maxlen=self.config.n_action_steps)

    @torch.no_grad()  # 推理时不需要梯度
    def select_action(self, batch: dict[str, Tensor]) -> Tensor:
        """
        选择单个动作（用于推理）
        
        这是推理时的主要接口。由于ACT预测的是动作块（chunk），
        但机器人需要逐帧执行，所以需要管理一个动作队列。
        
        工作流程：
        1. 如果动作队列为空，调用模型预测一个动作块
        2. 将动作块放入队列
        3. 从队列中取出第一个动作返回
        
        这样，模型只需要每n_action_steps步预测一次，提高了效率。
        
        Args:
            batch: 观察字典，包含图像和状态
            
        Returns:
            单个动作张量 (action_dim,)
        """
        self.eval()  # 设置为评估模式（关闭dropout等）

        # 如果启用了时间集成，使用集成器
        if self.config.temporal_ensemble_coeff is not None:
            actions = self.predict_action_chunk(batch)  # 预测动作块
            action = self.temporal_ensembler.update(actions)  # 时间集成
            return action

        # 动作队列逻辑：当队列为空时，预测新的动作块
        if len(self._action_queue) == 0:
            # 预测动作块 (batch_size, n_action_steps, action_dim)
            actions = self.predict_action_chunk(batch)[:, : self.config.n_action_steps]

            # 转置：从 (batch_size, n_action_steps, action_dim)
            # 转为 (n_action_steps, batch_size, action_dim)
            # 这样队列中每个元素是一个时间步的动作
            self._action_queue.extend(actions.transpose(0, 1))
        
        # 从队列中取出第一个动作（最旧的动作）
        return self._action_queue.popleft()

    @torch.no_grad()
    def predict_action_chunk(self, batch: dict[str, Tensor]) -> Tensor:
        """
        预测动作块（chunk of actions）
        
        这是模型的核心推理方法，直接调用ACT模型进行预测。
        
        Args:
            batch: 观察字典
            
        Returns:
            动作块张量 (batch_size, chunk_size, action_dim)
        """
        self.eval()  # 评估模式

        # 如果配置了图像特征，需要将多个摄像头的图像组织成列表
        if self.config.image_features:
            batch = dict(batch)  # 浅拷贝，避免修改原始batch
            # 将所有图像特征键组织成列表
            batch[OBS_IMAGES] = [batch[key] for key in self.config.image_features]

        # 调用模型进行预测
        # model(batch) 返回 (actions, (mu, log_sigma_x2))
        # 我们只需要actions，所以取[0]
        actions = self.model(batch)[0]
        return actions

    def forward(self, batch: dict[str, Tensor]) -> tuple[Tensor, dict]:
        """
        前向传播（用于训练）
        
        这是训练时的主要接口，计算损失并返回。
        
        Args:
            batch: 训练批次，包含：
                - observation.images.*: 图像观察
                - observation.state: 机器人状态
                - action: 真实动作（用于计算loss）
                - action_is_pad: 填充掩码（标记哪些动作是填充的）
        
        Returns:
            (loss, loss_dict): 总损失和损失字典
        """
        # 组织图像特征（如果有）
        if self.config.image_features:
            batch = dict(batch)  # 浅拷贝
            batch[OBS_IMAGES] = [batch[key] for key in self.config.image_features]

        # 模型前向传播
        # 返回: (预测动作, (mu, log_sigma_x2))
        # mu和log_sigma_x2是VAE潜在变量的分布参数
        actions_hat, (mu_hat, log_sigma_x2_hat) = self.model(batch)

        # 计算L1损失（预测动作与真实动作的差异）
        # action_is_pad标记填充的动作，这些不应该计算损失
        l1_loss = (
            F.l1_loss(batch[ACTION], actions_hat, reduction="none") 
            * ~batch["action_is_pad"].unsqueeze(-1)  # 掩码：填充位置不计算损失
        ).mean()

        loss_dict = {"l1_loss": l1_loss.item()}
        
        # 如果使用VAE，需要计算KL散度损失
        if self.config.use_vae:
            # KL散度：衡量潜在变量分布与标准正态分布的差异
            # 公式：KL = -0.5 * (1 + log(σ²) - μ² - σ²)
            # 这里log_sigma_x2_hat = 2*log(σ)，所以需要exp(log_sigma_x2_hat/2) = σ
            mean_kld = (
                (-0.5 * (1 + log_sigma_x2_hat - mu_hat.pow(2) - (log_sigma_x2_hat).exp()))
                .sum(-1)  # 对潜在维度求和
                .mean()   # 对batch求平均
            )
            loss_dict["kld_loss"] = mean_kld.item()
            # 总损失 = L1损失 + KL损失 * 权重
            loss = l1_loss + mean_kld * self.config.kl_weight
        else:
            # 不使用VAE时，只有L1损失
            loss = l1_loss

        return loss, loss_dict


class ACTTemporalEnsembler:
    """
    时间集成器 - 对多个时间步的预测进行加权平均
    
    作用：提高动作预测的稳定性和平滑性
    原理：对历史预测进行指数加权平均，给较旧的预测更高权重
    
    参考：Algorithm 2 in ACT论文
    """
    
    def __init__(self, temporal_ensemble_coeff: float, chunk_size: int) -> None:
        """
        初始化时间集成器
        
        Args:
            temporal_ensemble_coeff: 时间集成系数
                - 0: 均匀权重
                - >0: 更重视旧动作（默认0.01）
                - <0: 更重视新动作
            chunk_size: 动作块大小
        """
        self.chunk_size = chunk_size
        
        # 计算权重：w_i = exp(-coeff * i)
        # i越大（越旧），权重越大（如果coeff>0）
        self.ensemble_weights = torch.exp(-temporal_ensemble_coeff * torch.arange(chunk_size))
        
        # 累积权重和（用于归一化）
        self.ensemble_weights_cumsum = torch.cumsum(self.ensemble_weights, dim=0)
        
        self.reset()

    def reset(self):
        """重置集成器状态"""
        self.ensembled_actions = None  # 集成后的动作
        self.ensembled_actions_count = None  # 每个时间步的集成计数

    def update(self, actions: Tensor) -> Tensor:
        """
        更新时间集成并返回下一个动作
        
        Args:
            actions: 新预测的动作块 (batch_size, chunk_size, action_dim)
            
        Returns:
            下一个动作 (batch_size, action_dim)
        """
        # 将权重移到正确的设备
        self.ensemble_weights = self.ensemble_weights.to(device=actions.device)
        self.ensemble_weights_cumsum = self.ensemble_weights_cumsum.to(device=actions.device)
        
        if self.ensembled_actions is None:
            # 第一次调用：直接使用预测的动作
            self.ensembled_actions = actions.clone()
            self.ensembled_actions_count = torch.ones(
                (self.chunk_size, 1), dtype=torch.long, device=self.ensembled_actions.device
            )
        else:
            # 后续调用：在线更新集成
            # 对已有动作进行加权更新
            self.ensembled_actions *= self.ensemble_weights_cumsum[self.ensembled_actions_count - 1]
            self.ensembled_actions += actions[:, :-1] * self.ensemble_weights[self.ensembled_actions_count]
            self.ensembled_actions /= self.ensemble_weights_cumsum[self.ensembled_actions_count]
            
            # 更新计数
            self.ensembled_actions_count = torch.clamp(
                self.ensembled_actions_count + 1, max=self.chunk_size
            )
            
            # 添加新的最后一个动作（没有历史，直接添加）
            self.ensembled_actions = torch.cat([self.ensembled_actions, actions[:, -1:]], dim=1)
            self.ensembled_actions_count = torch.cat(
                [self.ensembled_actions_count, torch.ones_like(self.ensembled_actions_count[-1:])]
            )
        
        # 返回第一个动作（最旧的动作），并从队列中移除
        action, self.ensembled_actions, self.ensembled_actions_count = (
            self.ensembled_actions[:, 0],
            self.ensembled_actions[:, 1:],
            self.ensembled_actions_count[1:],
        )
        return action


class ACT(nn.Module):
    """
    Action Chunking Transformer - ACT的核心神经网络模型
    
    架构组成：
    1. VAE编码器（可选）：将动作序列编码为潜在变量
    2. 视觉编码器（ResNet backbone）：提取图像特征
    3. Transformer编码器：处理观察（图像+状态+潜在变量）
    4. Transformer解码器：生成动作序列
    5. 动作回归头：将解码器输出映射到动作空间
    
    数据流：
    观察 → 视觉编码器 → Transformer编码器 → Transformer解码器 → 动作
              ↓
          状态特征 ──────────┘
              ↓
        潜在变量（VAE） ────┘
    """
    
    def __init__(self, config: ACTConfig):
        """
        初始化ACT模型
        
        Args:
            config: ACT配置对象
        """
        super().__init__()
        self.config = config

        # ========== VAE编码器（可选）==========
        # 如果使用VAE，需要编码器将动作序列编码为潜在变量
        if self.config.use_vae:
            # VAE编码器：BERT风格的编码器
            # 输入：[CLS token, 机器人状态, 动作序列]
            # 输出：CLS token的表示，用于生成潜在变量分布参数
            self.vae_encoder = ACTEncoder(config, is_vae_encoder=True)
            
            # CLS token的嵌入（用于VAE编码器）
            self.vae_encoder_cls_embed = nn.Embedding(1, config.dim_model)
            
            # 机器人状态投影层（如果有）
            if self.config.robot_state_feature:
                self.vae_encoder_robot_state_input_proj = nn.Linear(
                    self.config.robot_state_feature.shape[0], 
                    config.dim_model
                )
            
            # 动作投影层：将动作投影到模型维度
            self.vae_encoder_action_input_proj = nn.Linear(
                self.config.action_feature.shape[0],
                config.dim_model,
            )
            
            # 潜在变量输出投影层：将CLS token表示投影到潜在变量分布参数
            # 输出维度 = latent_dim * 2 (mu和log_sigma_x2)
            self.vae_encoder_latent_output_proj = nn.Linear(
                config.dim_model, 
                config.latent_dim * 2
            )
            
            # VAE编码器的位置编码（固定正弦位置编码）
            num_input_token_encoder = 1 + config.chunk_size  # CLS + 动作序列
            if self.config.robot_state_feature:
                num_input_token_encoder += 1  # + 机器人状态
            self.register_buffer(
                "vae_encoder_pos_enc",
                create_sinusoidal_pos_embedding(num_input_token_encoder, config.dim_model).unsqueeze(0),
            )

        # ========== 视觉编码器（ResNet backbone）==========
        if self.config.image_features:
            # 加载预训练的ResNet模型（如ResNet18）
            backbone_model = getattr(torchvision.models, config.vision_backbone)(
                replace_stride_with_dilation=[False, False, config.replace_final_stride_with_dilation],
                weights=config.pretrained_backbone_weights,  # 预训练权重
                norm_layer=FrozenBatchNorm2d,  # 冻结BatchNorm（推理时更稳定）
            )
            # 提取layer4的特征图（不是最终分类输出）
            # 返回字典：{"feature_map": 特征图}
            self.backbone = IntermediateLayerGetter(
                backbone_model, 
                return_layers={"layer4": "feature_map"}
            )

        # ========== Transformer编码器 ==========
        # 处理观察：图像特征 + 状态 + 潜在变量
        self.encoder = ACTEncoder(config)
        
        # ========== Transformer解码器 ==========
        # 生成动作序列
        self.decoder = ACTDecoder(config)

        # ========== Transformer编码器输入投影层 ==========
        # 将各种输入投影到模型维度
        
        # 潜在变量投影
        self.encoder_latent_input_proj = nn.Linear(config.latent_dim, config.dim_model)
        
        # 机器人状态投影（如果有）
        if self.config.robot_state_feature:
            self.encoder_robot_state_input_proj = nn.Linear(
                self.config.robot_state_feature.shape[0], 
                config.dim_model
            )
        
        # 环境状态投影（如果有）
        if self.config.env_state_feature:
            self.encoder_env_state_input_proj = nn.Linear(
                self.config.env_state_feature.shape[0], 
                config.dim_model
            )
        
        # 图像特征投影（卷积层，将backbone输出投影到模型维度）
        if self.config.image_features:
            self.encoder_img_feat_input_proj = nn.Conv2d(
                backbone_model.fc.in_features,  # ResNet的fc层输入维度
                config.dim_model, 
                kernel_size=1
            )
        
        # ========== 位置编码 ==========
        # 1D特征的位置编码（潜在变量、状态等）
        n_1d_tokens = 1  # 潜在变量
        if self.config.robot_state_feature:
            n_1d_tokens += 1
        if self.config.env_state_feature:
            n_1d_tokens += 1
        self.encoder_1d_feature_pos_embed = nn.Embedding(n_1d_tokens, config.dim_model)
        
        # 2D特征的位置编码（图像特征图）
        if self.config.image_features:
            self.encoder_cam_feat_pos_embed = ACTSinusoidalPositionEmbedding2d(config.dim_model // 2)

        # ========== Transformer解码器位置编码 ==========
        # 可学习的位置编码（类似DETR的object queries）
        self.decoder_pos_embed = nn.Embedding(config.chunk_size, config.dim_model)

        # ========== 动作回归头 ==========
        # 将解码器输出映射到动作空间
        self.action_head = nn.Linear(config.dim_model, self.config.action_feature.shape[0])

        # 初始化参数
        self._reset_parameters()

    def _reset_parameters(self):
        """
        重置Transformer参数（Xavier均匀初始化）
        
        这是原始ACT代码使用的初始化方法。
        """
        for p in chain(self.encoder.parameters(), self.decoder.parameters()):
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)

    def forward(self, batch: dict[str, Tensor]) -> tuple[Tensor, tuple[Tensor, Tensor] | tuple[None, None]]:
        """
        前向传播
        
        Args:
            batch: 输入批次，包含：
                - observation.images.*: 图像 (B, C, H, W)
                - observation.state: 机器人状态 (B, state_dim)
                - action (训练时): 真实动作 (B, chunk_size, action_dim)
        
        Returns:
            (actions, (mu, log_sigma_x2)):
                - actions: 预测的动作序列 (B, chunk_size, action_dim)
                - mu: VAE潜在变量均值 (B, latent_dim) 或 None
                - log_sigma_x2: VAE潜在变量log方差 (B, latent_dim) 或 None
        """
        # 检查：训练时如果使用VAE，必须有action
        if self.config.use_vae and self.training:
            assert ACTION in batch, "使用VAE训练时必须提供action"

        # 获取batch大小
        batch_size = (
            batch[OBS_IMAGES][0].shape[0] 
            if OBS_IMAGES in batch 
            else batch[OBS_ENV_STATE].shape[0]
        )

        # ========== 步骤1：准备潜在变量（VAE编码器）==========
        if self.config.use_vae and ACTION in batch and self.training:
            # 训练时：使用VAE编码器生成潜在变量
            
            # 1.1 准备VAE编码器输入
            # CLS token嵌入
            cls_embed = einops.repeat(
                self.vae_encoder_cls_embed.weight, 
                "1 d -> b 1 d", 
                b=batch_size
            )  # (B, 1, D)
            
            # 机器人状态嵌入（如果有）
            if self.config.robot_state_feature:
                robot_state_embed = self.vae_encoder_robot_state_input_proj(batch[OBS_STATE])
                robot_state_embed = robot_state_embed.unsqueeze(1)  # (B, 1, D)
            
            # 动作嵌入
            action_embed = self.vae_encoder_action_input_proj(batch[ACTION])  # (B, S, D)

            # 拼接输入：[CLS, 状态, 动作序列]
            if self.config.robot_state_feature:
                vae_encoder_input = [cls_embed, robot_state_embed, action_embed]  # (B, S+2, D)
            else:
                vae_encoder_input = [cls_embed, action_embed]
            vae_encoder_input = torch.cat(vae_encoder_input, axis=1)

            # 1.2 位置编码
            pos_embed = self.vae_encoder_pos_enc.clone().detach()  # (1, S+2, D)

            # 1.3 填充掩码
            cls_joint_is_pad = torch.full(
                (batch_size, 2 if self.config.robot_state_feature else 1),
                False,
                device=batch[OBS_STATE].device,
            )
            key_padding_mask = torch.cat(
                [cls_joint_is_pad, batch["action_is_pad"]], axis=1
            )  # (B, seq+1 or 2)

            # 1.4 VAE编码器前向传播
            # 输入需要转置为 (seq, batch, dim) 格式
            cls_token_out = self.vae_encoder(
                vae_encoder_input.permute(1, 0, 2),
                pos_embed=pos_embed.permute(1, 0, 2),
                key_padding_mask=key_padding_mask,
            )[0]  # 取CLS token，形状 (B, D)
            
            # 1.5 生成潜在变量分布参数
            latent_pdf_params = self.vae_encoder_latent_output_proj(cls_token_out)
            mu = latent_pdf_params[:, : self.config.latent_dim]  # 均值
            log_sigma_x2 = latent_pdf_params[:, self.config.latent_dim :]  # 2*log(σ)

            # 1.6 重参数化技巧采样潜在变量
            # z = μ + σ * ε, 其中 ε ~ N(0,1)
            latent_sample = mu + log_sigma_x2.div(2).exp() * torch.randn_like(mu)
        else:
            # 推理时或不使用VAE：潜在变量设为全零
            mu = log_sigma_x2 = None
            latent_sample = torch.zeros(
                [batch_size, self.config.latent_dim], 
                dtype=torch.float32
            ).to(batch[OBS_STATE].device)

        # ========== 步骤2：准备Transformer编码器输入 ==========
        encoder_in_tokens = []  # 存储所有token
        encoder_in_pos_embed = []  # 存储所有位置编码
        
        # 2.1 潜在变量token
        encoder_in_tokens.append(self.encoder_latent_input_proj(latent_sample))
        encoder_in_pos_embed.append(self.encoder_1d_feature_pos_embed.weight[0].unsqueeze(1))
        
        # 2.2 机器人状态token（如果有）
        if self.config.robot_state_feature:
            encoder_in_tokens.append(self.encoder_robot_state_input_proj(batch[OBS_STATE]))
            encoder_in_pos_embed.append(self.encoder_1d_feature_pos_embed.weight[1].unsqueeze(1))
        
        # 2.3 环境状态token（如果有）
        if self.config.env_state_feature:
            encoder_in_tokens.append(self.encoder_env_state_input_proj(batch[OBS_ENV_STATE]))
            encoder_in_pos_embed.append(self.encoder_1d_feature_pos_embed.weight[-1].unsqueeze(1))

        # 2.4 图像特征tokens（每个摄像头）
        if self.config.image_features:
            for img in batch[OBS_IMAGES]:
                # 提取特征图
                cam_features = self.backbone(img)["feature_map"]  # (B, C, H, W)
                
                # 2D位置编码
                cam_pos_embed = self.encoder_cam_feat_pos_embed(cam_features).to(dtype=cam_features.dtype)
                
                # 投影到模型维度
                cam_features = self.encoder_img_feat_input_proj(cam_features)

                # 重排：从 (B, C, H, W) 转为 (H*W, B, C)
                # 这样每个像素成为一个token
                cam_features = einops.rearrange(cam_features, "b c h w -> (h w) b c")
                cam_pos_embed = einops.rearrange(cam_pos_embed, "b c h w -> (h w) b c")

                # 添加到token列表
                encoder_in_tokens.extend(list(cam_features))
                encoder_in_pos_embed.extend(list(cam_pos_embed))

        # 2.5 堆叠所有tokens
        encoder_in_tokens = torch.stack(encoder_in_tokens, axis=0)  # (seq_len, B, D)
        encoder_in_pos_embed = torch.stack(encoder_in_pos_embed, axis=0)  # (seq_len, 1, D)

        # ========== 步骤3：Transformer编码器 ==========
        encoder_out = self.encoder(encoder_in_tokens, pos_embed=encoder_in_pos_embed)
        # 输出形状: (seq_len, B, D)

        # ========== 步骤4：Transformer解码器 ==========
        # 4.1 初始化解码器输入（全零）
        decoder_in = torch.zeros(
            (self.config.chunk_size, batch_size, self.config.dim_model),
            dtype=encoder_in_pos_embed.dtype,
            device=encoder_in_pos_embed.device,
        )
        
        # 4.2 解码器前向传播
        decoder_out = self.decoder(
            decoder_in,  # 解码器输入（全零）
            encoder_out,  # 编码器输出
            encoder_pos_embed=encoder_in_pos_embed,  # 编码器位置编码
            decoder_pos_embed=self.decoder_pos_embed.weight.unsqueeze(1),  # 解码器位置编码
        )
        # 输出形状: (chunk_size, B, D)

        # ========== 步骤5：动作回归 ==========
        # 转置回 (B, chunk_size, D)
        decoder_out = decoder_out.transpose(0, 1)
        
        # 通过回归头得到动作
        actions = self.action_head(decoder_out)  # (B, chunk_size, action_dim)

        return actions, (mu, log_sigma_x2)


class ACTEncoder(nn.Module):
    """
    Transformer编码器 - 多层编码器层的堆叠
    
    作用：处理观察序列（图像特征、状态、潜在变量），
    提取有用的特征表示。
    """
    
    def __init__(self, config: ACTConfig, is_vae_encoder: bool = False):
        """
        初始化编码器
        
        Args:
            config: ACT配置
            is_vae_encoder: 是否为VAE编码器（层数不同）
        """
        super().__init__()
        self.is_vae_encoder = is_vae_encoder
        
        # 确定层数
        num_layers = (
            config.n_vae_encoder_layers 
            if self.is_vae_encoder 
            else config.n_encoder_layers
        )
        
        # 创建多层编码器
        self.layers = nn.ModuleList([
            ACTEncoderLayer(config) for _ in range(num_layers)
        ])
        
        # 层归一化（如果使用pre_norm，在层前归一化；否则在层后）
        self.norm = nn.LayerNorm(config.dim_model) if config.pre_norm else nn.Identity()

    def forward(
        self, 
        x: Tensor, 
        pos_embed: Tensor | None = None, 
        key_padding_mask: Tensor | None = None
    ) -> Tensor:
        """
        前向传播
        
        Args:
            x: 输入序列 (seq_len, batch, dim)
            pos_embed: 位置编码 (seq_len, batch, dim)
            key_padding_mask: 填充掩码 (batch, seq_len)
        
        Returns:
            编码后的序列 (seq_len, batch, dim)
        """
        # 逐层处理
        for layer in self.layers:
            x = layer(x, pos_embed=pos_embed, key_padding_mask=key_padding_mask)
        
        # 最终归一化
        x = self.norm(x)
        return x


class ACTEncoderLayer(nn.Module):
    """
    Transformer编码器层
    
    结构：
    1. 自注意力（Self-Attention）
    2. 残差连接 + 层归一化
    3. 前馈网络（Feed-Forward Network）
    4. 残差连接 + 层归一化
    """
    
    def __init__(self, config: ACTConfig):
        super().__init__()
        # 多头自注意力
        self.self_attn = nn.MultiheadAttention(
            config.dim_model, 
            config.n_heads, 
            dropout=config.dropout
        )

        # 前馈网络
        self.linear1 = nn.Linear(config.dim_model, config.dim_feedforward)
        self.dropout = nn.Dropout(config.dropout)
        self.linear2 = nn.Linear(config.dim_feedforward, config.dim_model)

        # 层归一化
        self.norm1 = nn.LayerNorm(config.dim_model)
        self.norm2 = nn.LayerNorm(config.dim_model)
        
        # Dropout
        self.dropout1 = nn.Dropout(config.dropout)
        self.dropout2 = nn.Dropout(config.dropout)

        # 激活函数
        self.activation = get_activation_fn(config.feedforward_activation)
        self.pre_norm = config.pre_norm  # 是否使用pre-norm

    def forward(
        self, 
        x, 
        pos_embed: Tensor | None = None, 
        key_padding_mask: Tensor | None = None
    ) -> Tensor:
        """
        编码器层前向传播
        
        Args:
            x: 输入 (seq_len, batch, dim)
            pos_embed: 位置编码
            key_padding_mask: 填充掩码
        
        Returns:
            输出 (seq_len, batch, dim)
        """
        skip = x  # 残差连接的输入
        
        # ========== 自注意力 ==========
        if self.pre_norm:
            x = self.norm1(x)  # Pre-norm：先归一化
        
        # 添加位置编码到query和key
        q = k = x if pos_embed is None else x + pos_embed
        
        # 自注意力
        x = self.self_attn(q, k, value=x, key_padding_mask=key_padding_mask)
        x = x[0]  # 只取输出，不要注意力权重
        
        # 残差连接
        x = skip + self.dropout1(x)
        
        # ========== 前馈网络 ==========
        if self.pre_norm:
            skip = x
            x = self.norm2(x)  # Pre-norm：先归一化
        else:
            x = self.norm1(x)  # Post-norm：后归一化
            skip = x
        
        # 前馈网络：Linear -> Activation -> Dropout -> Linear
        x = self.linear2(self.dropout(self.activation(self.linear1(x))))
        
        # 残差连接
        x = skip + self.dropout2(x)
        
        if not self.pre_norm:
            x = self.norm2(x)  # Post-norm：后归一化
        
        return x


class ACTDecoder(nn.Module):
    """
    Transformer解码器 - 多层解码器层的堆叠
    
    作用：基于编码器的输出，生成动作序列。
    """
    
    def __init__(self, config: ACTConfig):
        super().__init__()
        # 创建多层解码器
        self.layers = nn.ModuleList([
            ACTDecoderLayer(config) for _ in range(config.n_decoder_layers)
        ])
        # 最终归一化
        self.norm = nn.LayerNorm(config.dim_model)

    def forward(
        self,
        x: Tensor,
        encoder_out: Tensor,
        decoder_pos_embed: Tensor | None = None,
        encoder_pos_embed: Tensor | None = None,
    ) -> Tensor:
        """
        解码器前向传播
        
        Args:
            x: 解码器输入 (chunk_size, batch, dim)
            encoder_out: 编码器输出 (seq_len, batch, dim)
            decoder_pos_embed: 解码器位置编码
            encoder_pos_embed: 编码器位置编码
        
        Returns:
            解码器输出 (chunk_size, batch, dim)
        """
        # 逐层处理
        for layer in self.layers:
            x = layer(
                x, 
                encoder_out, 
                decoder_pos_embed=decoder_pos_embed, 
                encoder_pos_embed=encoder_pos_embed
            )
        
        # 最终归一化
        if self.norm is not None:
            x = self.norm(x)
        return x


class ACTDecoderLayer(nn.Module):
    """
    Transformer解码器层
    
    结构：
    1. 自注意力（Self-Attention）
    2. 交叉注意力（Cross-Attention）：关注编码器输出
    3. 前馈网络（Feed-Forward Network）
    每个子层都有残差连接和层归一化
    """
    
    def __init__(self, config: ACTConfig):
        super().__init__()
        # 自注意力（解码器内部）
        self.self_attn = nn.MultiheadAttention(
            config.dim_model, 
            config.n_heads, 
            dropout=config.dropout
        )
        
        # 交叉注意力（关注编码器）
        self.multihead_attn = nn.MultiheadAttention(
            config.dim_model, 
            config.n_heads, 
            dropout=config.dropout
        )

        # 前馈网络
        self.linear1 = nn.Linear(config.dim_model, config.dim_feedforward)
        self.dropout = nn.Dropout(config.dropout)
        self.linear2 = nn.Linear(config.dim_feedforward, config.dim_model)

        # 层归一化
        self.norm1 = nn.LayerNorm(config.dim_model)
        self.norm2 = nn.LayerNorm(config.dim_model)
        self.norm3 = nn.LayerNorm(config.dim_model)
        
        # Dropout
        self.dropout1 = nn.Dropout(config.dropout)
        self.dropout2 = nn.Dropout(config.dropout)
        self.dropout3 = nn.Dropout(config.dropout)

        # 激活函数
        self.activation = get_activation_fn(config.feedforward_activation)
        self.pre_norm = config.pre_norm

    def maybe_add_pos_embed(self, tensor: Tensor, pos_embed: Tensor | None) -> Tensor:
        """如果提供了位置编码，则添加到tensor"""
        return tensor if pos_embed is None else tensor + pos_embed

    def forward(
        self,
        x: Tensor,
        encoder_out: Tensor,
        decoder_pos_embed: Tensor | None = None,
        encoder_pos_embed: Tensor | None = None,
    ) -> Tensor:
        """
        解码器层前向传播
        
        Args:
            x: 解码器输入 (chunk_size, batch, dim)
            encoder_out: 编码器输出 (seq_len, batch, dim)
            decoder_pos_embed: 解码器位置编码
            encoder_pos_embed: 编码器位置编码
        
        Returns:
            输出 (chunk_size, batch, dim)
        """
        skip = x
        
        # ========== 自注意力 ==========
        if self.pre_norm:
            x = self.norm1(x)
        
        # Query和Key都加上位置编码
        q = k = self.maybe_add_pos_embed(x, decoder_pos_embed)
        
        # 自注意力
        x = self.self_attn(q, k, value=x)[0]
        
        # 残差连接
        x = skip + self.dropout1(x)
        
        if self.pre_norm:
            skip = x
            x = self.norm2(x)
        else:
            x = self.norm1(x)
            skip = x
        
        # ========== 交叉注意力 ==========
        # Query来自解码器，Key和Value来自编码器
        x = self.multihead_attn(
            query=self.maybe_add_pos_embed(x, decoder_pos_embed),  # 解码器query
            key=self.maybe_add_pos_embed(encoder_out, encoder_pos_embed),  # 编码器key
            value=encoder_out,  # 编码器value
        )[0]
        
        # 残差连接
        x = skip + self.dropout2(x)
        
        if self.pre_norm:
            skip = x
            x = self.norm3(x)
        else:
            x = self.norm2(x)
            skip = x
        
        # ========== 前馈网络 ==========
        x = self.linear2(self.dropout(self.activation(self.linear1(x))))
        
        # 残差连接
        x = skip + self.dropout3(x)
        
        if not self.pre_norm:
            x = self.norm3(x)
        
        return x


def create_sinusoidal_pos_embedding(num_positions: int, dimension: int) -> Tensor:
    """
    创建1D正弦位置编码（如Transformer论文中的方法）
    
    Args:
        num_positions: 位置数量
        dimension: 编码维度
    
    Returns:
        位置编码矩阵 (num_positions, dimension)
    """
    def get_position_angle_vec(position):
        # 计算每个维度的角度
        return [position / np.power(10000, 2 * (hid_j // 2) / dimension) for hid_j in range(dimension)]

    # 为每个位置计算角度
    sinusoid_table = np.array([get_position_angle_vec(pos_i) for pos_i in range(num_positions)])
    
    # 偶数维度用sin，奇数维度用cos
    sinusoid_table[:, 0::2] = np.sin(sinusoid_table[:, 0::2])  # 偶数维度
    sinusoid_table[:, 1::2] = np.cos(sinusoid_table[:, 1::2])  # 奇数维度
    
    return torch.from_numpy(sinusoid_table).float()


class ACTSinusoidalPositionEmbedding2d(nn.Module):
    """
    2D正弦位置编码 - 用于图像特征图
    
    为图像特征图的每个像素位置生成位置编码。
    """
    
    def __init__(self, dimension: int):
        """
        Args:
            dimension: 位置编码的维度（最终维度会是2*dimension）
        """
        super().__init__()
        self.dimension = dimension
        self._two_pi = 2 * math.pi
        self._eps = 1e-6
        self._temperature = 10000  # 温度参数（控制频率）

    def forward(self, x: Tensor) -> Tensor:
        """
        为2D特征图生成位置编码
        
        Args:
            x: 特征图 (B, C, H, W)
        
        Returns:
            位置编码 (1, C, H, W)
        """
        # 创建掩码（全1）
        not_mask = torch.ones_like(x[0, :1])  # (1, H, W)
        
        # 计算y和x方向的累积和（位置索引）
        y_range = not_mask.cumsum(1, dtype=torch.float32)  # (1, H, W)
        x_range = not_mask.cumsum(2, dtype=torch.float32)  # (1, H, W)

        # 归一化到[0, 2π]
        y_range = y_range / (y_range[:, -1:, :] + self._eps) * self._two_pi
        x_range = x_range / (x_range[:, :, -1:] + self._eps) * self._two_pi

        # 计算逆频率
        inverse_frequency = self._temperature ** (
            2 * (torch.arange(self.dimension, dtype=torch.float32, device=x.device) // 2) / self.dimension
        )

        # 应用频率
        x_range = x_range.unsqueeze(-1) / inverse_frequency  # (1, H, W, dim)
        y_range = y_range.unsqueeze(-1) / inverse_frequency  # (1, H, W, dim)

        # 生成sin/cos编码
        pos_embed_x = torch.stack(
            (x_range[..., 0::2].sin(), x_range[..., 1::2].cos()), dim=-1
        ).flatten(3)
        pos_embed_y = torch.stack(
            (y_range[..., 0::2].sin(), y_range[..., 1::2].cos()), dim=-1
        ).flatten(3)
        
        # 拼接y和x编码，转置为 (1, C, H, W)
        pos_embed = torch.cat((pos_embed_y, pos_embed_x), dim=3).permute(0, 3, 1, 2)
        
        return pos_embed


def get_activation_fn(activation: str) -> Callable:
    """
    根据字符串返回激活函数
    
    Args:
        activation: 激活函数名称（"relu", "gelu", "glu"）
    
    Returns:
        激活函数
    """
    if activation == "relu":
        return F.relu
    if activation == "gelu":
        return F.gelu
    if activation == "glu":
        return F.glu
    raise RuntimeError(f"激活函数应该是 relu/gelu/glu，而不是 {activation}.")
