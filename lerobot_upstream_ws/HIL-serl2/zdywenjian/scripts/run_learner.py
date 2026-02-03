#!/usr/bin/env python3
"""
HIL-SERL Learner 启动脚本（Python 包装）
确保所有必要的模块在配置解析前被导入。
concurrency.learner=processes 时，spawn 子进程会重跑本脚本；仅在主进程执行 train_cli 和 argv 设置。
"""

import sys
import os

# 导入所有必要的模块以注册类型（必须在配置解析前导入）
from lerobot.robots import so101_follower
from lerobot.teleoperators import so101_leader
from lerobot.cameras import opencv
from lerobot.policies.sac.configuration_sac import SACConfig

from lerobot.rl.learner import train_cli


def _main():
    config_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'configs',
        'train_config_hilserl.json'
    )
    import json
    with open(config_path, 'r') as f:
        config = json.load(f)
        if config.get('resume', False):
            out_dir = config.get('output_dir')
            out_dir_abs = os.path.abspath(out_dir) if out_dir else None
            ckpt_cfg = os.path.join(out_dir_abs or '', 'checkpoints', 'last', 'pretrained_model', 'train_config.json')
            if out_dir_abs and os.path.exists(ckpt_cfg):
                sys.argv = ['learner', f'--config_path={ckpt_cfg}', '--resume=true', f'--output_dir={out_dir_abs}']
            else:
                sys.argv = ['learner', '--config_path', config_path]
        else:
            sys.argv = ['learner', '--config_path', config_path]
    train_cli()


if __name__ == "__main__":
    import multiprocessing as mp
    if mp.current_process().name == "MainProcess":
        _main()
