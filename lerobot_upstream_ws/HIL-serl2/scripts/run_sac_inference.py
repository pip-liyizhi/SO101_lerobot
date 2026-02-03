#!/usr/bin/env python
"""
用训练好的 SAC checkpoint 在真实机器人上做纯推理（不连 Learner、不发送数据）。

用法（在 lerobot_upstream_ws 目录下）:
  python HIL-serl2/scripts/run_sac_inference.py \\
    --config_path HIL-serl2/configs/policy_train.json \\
    --checkpoint_dir outputs/train/hil_online_policy_train/checkpoints/200000

  或使用 last:
    --checkpoint_dir outputs/train/hil_online_policy_train/checkpoints/last

按 Ctrl+C 退出。
"""
from __future__ import annotations

import argparse
import logging
import os
import time

import torch

# 校准/连接后总线可能未就绪，需重试
_CONNECTION_RETRY_COUNT = 3
_CONNECTION_RETRY_DELAY_S = 3.0
from torch import nn

from lerobot.cameras import opencv  # noqa: F401
from lerobot.configs.train import TrainRLServerPipelineConfig
from lerobot.policies.factory import make_policy
from lerobot.policies.sac.modeling_sac import SACPolicy
from lerobot.processor import TransitionKey
from lerobot.robots import so100_follower  # noqa: F401
from lerobot.teleoperators import gamepad, so101_leader  # noqa: F401
from lerobot.utils.random_utils import set_seed
from lerobot.utils.robot_utils import precise_sleep
from lerobot.utils.utils import get_safe_torch_device, init_logging

from lerobot.rl.gym_manipulator import (
    create_transition,
    make_processors,
    make_robot_env,
    step_env_and_process_transition,
    _start_hil_keyboard_listener,
)


def resolve_checkpoint_dir(checkpoint_dir: str) -> str:
    """若为 last，解析为实际 checkpoint 目录."""
    path = os.path.abspath(checkpoint_dir)
    if os.path.basename(path) == "last" and os.path.islink(path):
        path = os.path.realpath(path)
    return path


def run_inference(
    cfg: TrainRLServerPipelineConfig,
    checkpoint_dir: str,
    max_episodes: int | None = None,
    use_hil_keys: bool = True,
) -> None:
    """纯推理循环：加载 checkpoint，在真实 env 上跑策略，不连 Learner."""
    checkpoint_dir = resolve_checkpoint_dir(checkpoint_dir)
    pretrained_path = os.path.join(checkpoint_dir, "pretrained_model")
    if not os.path.isdir(pretrained_path):
        raise FileNotFoundError(f"Checkpoint 目录下未找到 pretrained_model: {pretrained_path}")

    # 覆盖 config 中的 pretrained_path，供 make_policy 加载权重
    cfg.policy.pretrained_path = pretrained_path

    set_seed(cfg.seed)
    device = get_safe_torch_device(cfg.policy.device, log=True)
    torch.backends.cudnn.benchmark = True
    torch.backends.cuda.matmul.allow_tf32 = True

    logging.info("创建环境与处理器...")
    last_err = None
    for attempt in range(1, _CONNECTION_RETRY_COUNT + 1):
        try:
            online_env, teleop_device = make_robot_env(cfg=cfg.env)
            break
        except ConnectionError as e:
            last_err = e
            if "status packet" in str(e).lower() or "sync read" in str(e).lower():
                logging.warning(
                    "电机总线首次读取失败（校准后常见），%ds 后重试 (%d/%d): %s",
                    _CONNECTION_RETRY_DELAY_S,
                    attempt,
                    _CONNECTION_RETRY_COUNT,
                    e,
                )
                time.sleep(_CONNECTION_RETRY_DELAY_S)
            else:
                raise
    else:
        if last_err is not None:
            raise last_err
    env_processor, action_processor = make_processors(
        online_env, teleop_device, cfg.env, cfg.policy.device
    )

    if use_hil_keys:
        _control_mode = getattr(cfg.env.processor, "control_mode", "") or ""
        if _control_mode == "leader":
            _start_hil_keyboard_listener(initial_intervention=False)
            logging.info("[INFERENCE] L/S/ESC 键盘监听已启动（可按 L 遥操作、ESC 结束回合）")

    logging.info("加载策略: %s", pretrained_path)
    policy: SACPolicy = make_policy(cfg=cfg.policy, env_cfg=cfg.env)
    policy = policy.eval()
    assert isinstance(policy, nn.Module)
    # 推理时用 SAC 均值代替采样，行为更稳定
    if getattr(policy, "name", None) == "sac":
        _orig_select = policy.select_action
        @torch.no_grad()
        def _select_mean(batch):
            obs_feat = None
            if policy.shared_encoder and policy.actor.encoder.has_images:
                obs_feat = policy.actor.encoder.get_cached_image_features(batch)
            _, _, means = policy.actor(batch, obs_feat)
            if getattr(policy.config, "num_discrete_actions", None) is not None:
                disc = policy.discrete_critic(batch, obs_feat)
                means = torch.cat([means, torch.argmax(disc, dim=-1, keepdim=True)], dim=-1)
            return means
        policy.select_action = _select_mean
        logging.info("[INFERENCE] SAC 使用确定性输出（均值）")

    obs, info = online_env.reset()
    env_processor.reset()
    action_processor.reset()
    transition = create_transition(observation=obs, info=info)
    transition = env_processor(transition)

    episode_idx = 1
    episode_step = 0
    _announce_interval = 100

    try:
        while max_episodes is None or episode_idx <= max_episodes:
            start_time = time.perf_counter()

            observation = {
                k: v
                for k, v in transition[TransitionKey.OBSERVATION].items()
                if k in cfg.policy.input_features
            }
            action = policy.select_action(batch=observation)

            new_transition = step_env_and_process_transition(
                env=online_env,
                transition=transition,
                action=action,
                env_processor=env_processor,
                action_processor=action_processor,
            )
            transition = new_transition

            done = new_transition.get(TransitionKey.DONE, False)
            truncated = new_transition.get(TransitionKey.TRUNCATED, False)
            reward = new_transition[TransitionKey.REWARD]
            episode_step += 1

            if episode_step > 0 and episode_step % _announce_interval == 0:
                print(
                    f"\r【推理 第 {episode_idx} 回合】已 {episode_step} 步",
                    end="",
                    flush=True,
                )

            if done or truncated:
                success_flag = "成功" if reward else "失败"
                print(f"\n【第 {episode_idx} 回合结束】{success_flag}，奖励: {reward:.2f}")
                episode_step = 0
                episode_idx += 1
                if max_episodes is not None and episode_idx > max_episodes:
                    break
                obs, info = online_env.reset()
                env_processor.reset()
                action_processor.reset()
                transition = create_transition(observation=obs, info=info)
                transition = env_processor(transition)

            if cfg.env.fps is not None:
                dt_time = time.perf_counter() - start_time
                precise_sleep(1 / cfg.env.fps - dt_time)
    except KeyboardInterrupt:
        print("\n[INFERENCE] 已按 Ctrl+C，退出推理")


def main() -> None:
    parser = argparse.ArgumentParser(description="SAC 训练 checkpoint 纯推理（不连 Learner）")
    parser.add_argument(
        "--config_path",
        type=str,
        default="HIL-serl2/configs/policy_train.json",
        help="训练用 config JSON（与 policy_train 一致）",
    )
    parser.add_argument(
        "--checkpoint_dir",
        type=str,
        default="outputs/train/hil_online_policy_train/checkpoints/last",
        help="checkpoint 目录，如 .../checkpoints/200000 或 .../checkpoints/last",
    )
    parser.add_argument(
        "--max_episodes",
        type=int,
        default=None,
        help="最多跑多少回合后退出，不设则一直跑直到 Ctrl+C",
    )
    parser.add_argument(
        "--no_hil_keys",
        action="store_true",
        help="不启动 L/S/ESC 键盘监听（纯策略，仅 Ctrl+C 退出）",
    )
    args = parser.parse_args()

    # 加载 config（与 actor 相同方式）；推理时用 actor 角色跳过 resume/config_path 校验
    os.environ["LEROBOT_RL_ROLE"] = "actor"
    cfg = TrainRLServerPipelineConfig.from_pretrained(args.config_path)
    if hasattr(cfg, "validate"):
        try:
            cfg.validate()
        except Exception as e:
            logging.warning("Config validate 有告警（推理可忽略）: %s", e)

    log_dir = os.path.join(cfg.output_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "inference.log")
    init_logging(log_file=log_file, display_pid=True)
    logging.info("推理 checkpoint: %s", args.checkpoint_dir)

    run_inference(
        cfg=cfg,
        checkpoint_dir=args.checkpoint_dir,
        max_episodes=args.max_episodes,
        use_hil_keys=not args.no_hil_keys,
    )


if __name__ == "__main__":
    main()
