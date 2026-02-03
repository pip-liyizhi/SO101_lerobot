#!/usr/bin/env python3
"""
智能监控预训练：持续检测训练状态，遇错自动修复并重启，直到训练成功。
- 成功条件：任一预训练输出目录存在 checkpoints/020000 或 checkpoints/last（且步数>=20000）
- 进程不在时：解析最新日志判断错误类型，应用修复（resume/减 batch/换目录），再启动
- 进程在时：扫描日志末尾是否有致命错误，若有则杀进程并带修复重启
- 永不停止，直到成功。
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

WORKSPACE = "/home/leaprobotics002/project/lerobot_upstream_ws"
CONFIG_PATH = os.path.join(WORKSPACE, "HIL-serl2/configs/train_config_hil_all_rounds_pretrain_full.json")
OUTPUT_BASE = os.path.join(WORKSPACE, "outputs/train")
BASE_NAME = "hil_all_rounds_pretrain_full"
MONITOR_LOG = os.path.join(OUTPUT_BASE, "agent_monitor.log")
SUCCESS_STEP = 20000  # 至少训练到 2w 步视为成功
CHECK_INTERVAL = 90  # 秒
LOG_TAIL_LINES = 800  # 扫描最后 N 行判断是否致命错误


def _log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        with open(MONITOR_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _get_pretrain_pid() -> int | None:
    try:
        out = subprocess.run(
            ["pgrep", "-f", "run_learner_pretrain_full.py"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            return int(out.stdout.strip().split()[0])
    except Exception:
        pass
    return None


def _success_dirs() -> list[str]:
    """返回已满足成功条件的输出目录列表。"""
    found = []
    out_root = Path(OUTPUT_BASE)
    if not out_root.exists():
        return found
    for d in out_root.iterdir():
        if not d.is_dir():
            continue
        if not d.name.startswith(BASE_NAME):
            continue
        ckpt_20k = d / "checkpoints" / "020000"
        ckpt_last = d / "checkpoints" / "last"
        if ckpt_20k.exists():
            found.append(str(d))
            continue
        if ckpt_last.exists():
            step_file = ckpt_last / "training_state" / "training_step.json"
            if step_file.exists():
                try:
                    with open(step_file) as f:
                        data = json.load(f)
                    step = data.get("optimization_step") or data.get("step") or 0
                    if step >= SUCCESS_STEP:
                        found.append(str(d))
                except Exception:
                    pass
    return found


def _all_pretrain_output_dirs() -> list[tuple[float, str]]:
    """返回 (mtime, path) 的列表，按 mtime 降序。"""
    out_root = Path(OUTPUT_BASE)
    if not out_root.exists():
        return []
    result = []
    for d in out_root.iterdir():
        if not d.is_dir() or not d.name.startswith(BASE_NAME):
            continue
        logs = d / "logs"
        mtime = d.stat().st_mtime
        if logs.exists():
            for f in logs.glob("*.log"):
                t = f.stat().st_mtime
                if t > mtime:
                    mtime = t
        result.append((mtime, str(d)))
    result.sort(key=lambda x: -x[0])
    return result


def _latest_log_file() -> str | None:
    dirs = _all_pretrain_output_dirs()
    for _, d in dirs:
        logs_dir = Path(d) / "logs"
        if not logs_dir.exists():
            continue
        candidates = list(logs_dir.glob("*.log"))
        if not candidates:
            continue
        best = max(candidates, key=lambda p: p.stat().st_mtime)
        return str(best)
    return None


def _last_n_lines(path: str, n: int) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        return "".join(lines[-n:])
    except Exception:
        return ""


def _has_fatal_error_in_log(log_path: str) -> tuple[bool, str]:
    """扫描日志最后若干行，返回 (是否致命错误, 错误类型描述)。"""
    text = _last_n_lines(log_path, LOG_TAIL_LINES)
    if not text.strip():
        return False, ""
    if "Traceback (most recent call last):" in text or "Traceback (" in text:
        if "CUDA out of memory" in text or "OutOfMemoryError" in text:
            return True, "CUDA_OOM"
        if "FileExistsError" in text:
            return True, "FileExistsError"
        if "RuntimeError" in text:
            return True, "RuntimeError"
        return True, "Traceback"
    if "CUDA out of memory" in text:
        return True, "CUDA_OOM"
    if "FileExistsError" in text:
        return True, "FileExistsError"
    return False, ""


def _reduce_batch_size() -> bool:
    """将配置中 batch_size 减半（最小 64），返回是否修改过。"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cur = cfg.get("batch_size", 256)
        if cur <= 64:
            return False
        new_batch = max(64, cur // 2)
        cfg["batch_size"] = new_batch
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        _log(f"已将 batch_size 从 {cur} 降为 {new_batch}")
        return True
    except Exception as e:
        _log(f"减少 batch_size 失败: {e}")
        return False


def _output_dir_has_checkpoint(out_dir: str) -> bool:
    ckpt = os.path.join(out_dir, "checkpoints", "last", "pretrained_model", "train_config.json")
    return os.path.isfile(ckpt)


def _kill_pretrain() -> None:
    pid = _get_pretrain_pid()
    if pid is None:
        return
    _log(f"终止预训练进程 PID={pid}")
    try:
        os.kill(pid, 9)
        time.sleep(2)
    except Exception as e:
        _log(f"kill 失败: {e}")
    if _get_pretrain_pid() is not None:
        subprocess.run(["pkill", "-9", "-f", "run_learner_pretrain_full.py"], timeout=5)


def _start_pretrain(resume: bool = False, output_dir_override: str | None = None) -> None:
    if output_dir_override and os.path.isdir(output_dir_override):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            cfg["output_dir"] = output_dir_override
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
            _log(f"已将配置 output_dir 设为: {output_dir_override}")
        except Exception as e:
            _log(f"写入 output_dir 失败: {e}")
    env = os.environ.copy()
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    if resume:
        env["PRETRAIN_FULL_RESUME"] = "1"
    cmd = [
        "bash", "-c",
        f"cd {WORKSPACE} && source venv_gpu/bin/activate && "
        "bash HIL-serl2/scripts/start_pretrain_full.sh"
    ]
    log_outer = os.path.join(OUTPUT_BASE, "pretrain_start.log")
    _log(f"启动预训练 (resume={resume})，输出追加到 {log_outer}")
    with open(log_outer, "a", encoding="utf-8") as f:
        f.write(f"\n--- started at {time.strftime('%Y-%m-%d %H:%M:%S')} resume={resume} ---\n")
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=WORKSPACE,
            env=env,
            stdout=open(log_outer, "ab"),
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        _log(f"预训练已后台启动 PID={proc.pid}")
    except Exception as e:
        _log(f"启动预训练失败: {e}")


def _run_tick() -> str:
    """执行一次检测与动作，返回 'success' | 'running' | 'restarted' | 'started' | 'noop'。"""
    # 1. 成功？
    success = _success_dirs()
    if success:
        _log(f"训练已成功完成: {success}")
        return "success"

    # 2. 进程是否在跑
    pid = _get_pretrain_pid()
    latest_log = _latest_log_file()

    if pid is not None:
        # 进程在跑：仅当日志末尾出现致命错误时才杀进程并重启（避免误杀正常加载/训练）
        if latest_log:
            fatal, err_type = _has_fatal_error_in_log(latest_log)
            if fatal:
                _log(f"检测到致命错误 [{err_type}]，将终止并修复后重启")
                _kill_pretrain()
                time.sleep(3)
                if err_type == "CUDA_OOM":
                    _reduce_batch_size()
                dirs = _all_pretrain_output_dirs()
                resume_dir = next((d for _, d in dirs if _output_dir_has_checkpoint(d)), None)
                _start_pretrain(resume=bool(resume_dir), output_dir_override=resume_dir)
                return "restarted"
        return "noop"  # 进程正常跑，本轮不操作

    # 3. 进程不在：根据最新日志决定是 resume 还是新开，必要时修复
        if latest_log:
            fatal, err_type = _has_fatal_error_in_log(latest_log)
            if err_type == "CUDA_OOM":
                _reduce_batch_size()
        dirs = _all_pretrain_output_dirs()
        resume_dir = next((d for _, d in dirs if _output_dir_has_checkpoint(d)), None)
        can_resume = bool(resume_dir)
        _log(f"进程已退出，错误类型={err_type}，可 resume={can_resume}，正在重新启动")
        _start_pretrain(resume=can_resume, output_dir_override=resume_dir)
        return "started"

    _log("未找到预训练日志，将启动新训练")
    _start_pretrain(resume=False)
    return "started"


def main() -> int:
    os.makedirs(OUTPUT_BASE, exist_ok=True)
    _log("========== 智能监控预训练启动，直至训练成功 ==========")
    tick_count = 0
    while True:
        tick_count += 1
        try:
            result = _run_tick()
            if result == "success":
                _log("监控正常退出：训练已成功。")
                return 0
            if result in ("restarted", "started"):
                # 刚启动，多等一会再检查，避免立刻又扫到旧日志里的错误
                time.sleep(60)
        except Exception as e:
            _log(f"本轮检测异常: {e}")
            import traceback
            traceback.print_exc()
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    sys.exit(main())
