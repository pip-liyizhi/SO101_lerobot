#!/usr/bin/env python3
"""
policy_train.json 专用 Learner 启动包装：在配置解析前导入 so101_follower/so101_leader，
避免 KeyError: 'so101_follower'。
"""

import sys
import os

# 必须在配置解析前导入，否则 env.robot.type=so101_follower 无法解码
from lerobot.robots import so101_follower  # noqa: F401
from lerobot.teleoperators import so101_leader  # noqa: F401
from lerobot.cameras import opencv  # noqa: F401
from lerobot.policies.sac.configuration_sac import SACConfig  # noqa: F401

from lerobot.rl.learner import train_cli


def _main():
    config_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "configs",
        "policy_train.json",
    )
    import json
    with open(config_path, "r") as f:
        config = json.load(f)
        if config.get("resume", False):
            out_dir = config.get("output_dir")
            out_dir_abs = os.path.abspath(out_dir) if out_dir else None
            ckpt_cfg = os.path.join(
                out_dir_abs or "", "checkpoints", "last", "pretrained_model", "train_config.json"
            )
            if out_dir_abs and os.path.exists(ckpt_cfg):
                sys.argv = ["learner", f"--config_path={ckpt_cfg}", "--resume=true", f"--output_dir={out_dir_abs}"]
            else:
                sys.argv = ["learner", "--config_path", config_path]
        else:
            sys.argv = ["learner", "--config_path", config_path]
    train_cli()


if __name__ == "__main__":
    import multiprocessing as mp
    if mp.current_process().name == "MainProcess":
        _main()
