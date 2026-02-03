#!/usr/bin/env python3
"""
HIL-SERL 离线预训练（一次性全量加载、跑完整个流程）
- 配置: train_config_hil_all_rounds_pretrain_full.json
- 行为: 先一次性加载全部 6 万+ 条数据，再训练至结束；支持 resume，异常时打印完整堆栈并退出供外层重试
"""

import json
import os
import sys
import traceback
from pathlib import Path

# 在解析配置前注册类型
from lerobot.robots import so101_follower  # noqa: F401
from lerobot.teleoperators import so101_leader  # noqa: F401
from lerobot.cameras import opencv  # noqa: F401
from lerobot.policies.sac.configuration_sac import SACConfig  # noqa: F401

from lerobot.rl.learner import train_cli

CONFIG_NAME = "train_config_hil_all_rounds_pretrain_full.json"
LAST_CKPT_CONFIG = "checkpoints/last/pretrained_model/train_config.json"


def _config_dir():
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "configs")


def _config_path():
    return os.path.join(_config_dir(), CONFIG_NAME)


def _check_dataset(config: dict) -> None:
    """启动前检查数据集目录存在且含 meta/info.json，避免加载阶段才报错。"""
    root = config.get("dataset", {}).get("root") or ""
    if not root:
        return
    path = Path(root)
    if not path.exists():
        print(f"[PRETRAIN_FULL] 错误: 数据集目录不存在: {path}", file=sys.stderr)
        sys.exit(1)
    info = path / "meta" / "info.json"
    if not info.exists():
        print(f"[PRETRAIN_FULL] 错误: 数据集不完整（缺少 meta/info.json）: {path}", file=sys.stderr)
        sys.exit(1)
    print(f"[PRETRAIN_FULL] 数据集目录检查通过: {path}")


def _ensure_output_dirs(config: dict) -> None:
    """确保 output_dir 与 output_dir/logs 存在，避免首次写日志/缓存失败。"""
    out = config.get("output_dir") or ""
    if not out:
        return
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, "logs").mkdir(parents=True, exist_ok=True)


def _has_checkpoint(out_abs: str) -> bool:
    return out_abs and os.path.isfile(os.path.join(out_abs, LAST_CKPT_CONFIG))


def _find_fresh_output_dir(base_dir: str) -> str:
    """若 base_dir 已存在且无 checkpoint，返回一个不存在的 output_dir（base_run2, base_run3, ...）。"""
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


def _build_argv(config: dict, force_resume: bool) -> None:
    out_dir = config.get("output_dir") or ""
    out_abs = os.path.abspath(out_dir) if out_dir else None

    if force_resume and _has_checkpoint(out_abs):
        ckpt_cfg = os.path.join(out_abs, LAST_CKPT_CONFIG)
        sys.argv = [
            "learner",
            f"--config_path={ckpt_cfg}",
            "--resume=true",
            f"--output_dir={out_abs}",
        ]
        print(f"[PRETRAIN_FULL] 按 resume 启动，使用: {ckpt_cfg}")
        return
    if config.get("resume", False) and _has_checkpoint(out_abs):
        ckpt_cfg = os.path.join(out_abs, LAST_CKPT_CONFIG)
        sys.argv = [
            "learner",
            f"--config_path={ckpt_cfg}",
            "--resume=true",
            f"--output_dir={out_abs}",
        ]
        return
    # 未 resume：若配置的 output_dir 已存在且无 checkpoint，改用新目录避免 FileExistsError
    config_path = _config_path()
    effective_out = _find_fresh_output_dir(out_dir)
    if os.path.abspath(effective_out) != out_abs:
        print(f"[PRETRAIN_FULL] 输出目录已存在且无 checkpoint，使用新目录: {effective_out}")
        sys.argv = ["learner", "--config_path", config_path, f"--output_dir={effective_out}"]
    else:
        sys.argv = ["learner", "--config_path", config_path]


def _main() -> int:
    config_path = _config_path()
    if not os.path.isfile(config_path):
        print(f"[PRETRAIN_FULL] 错误: 配置文件不存在: {config_path}", file=sys.stderr)
        return 1

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    force_resume = os.environ.get("PRETRAIN_FULL_RESUME", "").strip().lower() in ("1", "true", "yes")
    _build_argv(config, force_resume)

    _check_dataset(config)
    _ensure_output_dirs(config)

    try:
        train_cli()
        return 0
    except Exception as e:
        print("[PRETRAIN_FULL] 训练过程异常:", file=sys.stderr)
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    # spawn 子进程会重跑本脚本，只在主进程执行
    import multiprocessing as mp
    if mp.current_process().name == "MainProcess":
        sys.exit(_main())
