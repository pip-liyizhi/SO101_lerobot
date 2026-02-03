#!/usr/bin/env python3
"""
LeRobot HIL-SERL 标准预训练：仅用离线数据集训练 Learner，不接 Actor。
与官方方式一致：python -m lerobot.rl.learner --config_path <config>
此处通过本脚本注册 so101 等组件后调用 train_cli，配置见 train_config_hil_pretrain.json。
"""

import json
import os
import sys

# 在解析配置前注册机器人/遥操作/相机类型（与 run_learner.py 一致）
from lerobot.robots import so101_follower  # noqa: F401
from lerobot.teleoperators import so101_leader  # noqa: F401
from lerobot.cameras import opencv  # noqa: F401
from lerobot.policies.sac.configuration_sac import SACConfig  # noqa: F401

from lerobot.rl.learner import train_cli

CONFIG_NAME = "train_config_hil_pretrain.json"
LAST_CKPT = "checkpoints/last/pretrained_model/train_config.json"


def _has_checkpoint(out_abs):
    return out_abs and os.path.isfile(os.path.join(out_abs, LAST_CKPT))


def _find_fresh_output_dir(base_dir):
    """若 base_dir 已存在且无 checkpoint，返回不存在的 output_dir（base_run2, base_run3, ...）。"""
    base = base_dir.rstrip("/")
    if not os.path.isdir(base):
        return base
    if _has_checkpoint(os.path.abspath(base)):
        return base
    for n in range(2, 999):
        candidate = f"{base}_run{n}"
        if not os.path.isdir(candidate):
            return candidate
        if _has_checkpoint(os.path.abspath(candidate)):
            return candidate
    return f"{base}_run999"


def _main():
    config_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs")
    config_path = os.path.join(config_dir, CONFIG_NAME)

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    out_dir = config.get("output_dir") or ""
    out_abs = os.path.abspath(out_dir) if out_dir else None

    if config.get("resume", False) and _has_checkpoint(out_abs):
        ckpt_cfg = os.path.join(out_abs, LAST_CKPT)
        sys.argv = [
            "learner",
            f"--config_path={ckpt_cfg}",
            "--resume=true",
            f"--output_dir={out_abs}",
        ]
    else:
        effective_out = _find_fresh_output_dir(out_dir)
        if os.path.abspath(effective_out) != out_abs:
            sys.argv = ["learner", "--config_path", config_path, f"--output_dir={effective_out}"]
        else:
            sys.argv = ["learner", "--config_path", config_path]

    train_cli()


if __name__ == "__main__":
    import multiprocessing as mp
    if mp.current_process().name == "MainProcess":
        _main()
