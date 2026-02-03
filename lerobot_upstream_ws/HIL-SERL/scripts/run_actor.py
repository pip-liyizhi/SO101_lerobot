#!/usr/bin/env python3
"""
HIL-SERL Actor 启动脚本（Python 包装）
确保所有必要的模块在配置解析前被导入。
支持 L 键切换遥操作：后台线程写 /tmp/hil_intervention_requested，hil_processor 会读取。
"""

import sys
import os
import threading

# 初始化 L 键遥操作标志文件，供 hil_processor 读取
_HIL_FLAG_PATH = "/tmp/hil_intervention_requested"
# [ZELANDO_MOD] s/ESC 写入此文件，HILTeleopEventsFromFileStep 读取后设置 success/terminate
_HIL_TELEOP_EVENTS_PATH = "/tmp/hil_teleop_events"
try:
    with open(_HIL_FLAG_PATH, "w") as _f:
        _f.write("0")
except Exception:
    pass


def _keyboard_listener():
    """[ZELANDO_MOD] 后台线程：L 键切换遥操作；s 标记成功并结束回合；ESC 标记失败并结束回合。"""
    try:
        import select
        import termios
        import tty
        _flag = "0"
        _stdin = sys.stdin
        _fd = _stdin.fileno()
        _old = termios.tcgetattr(_fd)
        try:
            tty.setcbreak(_fd)
            while True:
                if select.select([_stdin], [], [], 0.1)[0]:
                    c = _stdin.read(1)
                    if c in ("l", "L"):
                        _flag = "1" if _flag == "0" else "0"
                        try:
                            with open(_HIL_FLAG_PATH, "w") as _f:
                                _f.write(_flag)
                                _f.flush()
                                if hasattr(os, "fsync"):
                                    try:
                                        os.fsync(_f.fileno())
                                    except Exception:
                                        pass
                            mode = "遥操作" if _flag == "1" else "策略（自由探索）"
                            print(f"\n[键盘] 已按 L，切换为：{mode}")
                        except Exception:
                            pass
                    elif c == "s" or c == "S":
                        try:
                            with open(_HIL_TELEOP_EVENTS_PATH, "w") as _f:
                                _f.write("success")
                            print("\n[键盘] 已按 s，本回合标记为成功并保存。")
                        except Exception:
                            pass
                    elif c == "\x1b":  # ESC
                        try:
                            with open(_HIL_TELEOP_EVENTS_PATH, "w") as _f:
                                _f.write("terminate")
                            print("\n[键盘] 已按 ESC，本回合标记为失败并结束。")
                        except Exception:
                            pass
        finally:
            termios.tcsetattr(_fd, termios.TCSADRAIN, _old)
    except Exception:
        pass


# 仅在主进程、且有 stdin 时启动键盘监听（避免重定向时卡住）
if hasattr(sys.stdin, "fileno") and sys.stdin.isatty():
    _t = threading.Thread(target=_keyboard_listener, daemon=True)
    _t.start()

# 导入所有必要的模块以注册类型（必须在配置解析前导入）
from lerobot.robots import so101_follower
from lerobot.teleoperators import so101_leader
from lerobot.cameras import opencv
from lerobot.policies.sac.configuration_sac import SACConfig

# 设置命令行参数
config_path = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    'configs',
    'train_config_hilserl.json'
)

# 关键说明：
# - Actor 必须使用 train_config_hilserl.json（含 urdf/IK/相机/串口），否则 urdf_path=null → Action must have 6 elements, got 1。
# - 若传 resume=false 且 output_dir 已存在，lerobot 的 validate() 会抛 FileExistsError，因此这里传 resume=true 仅用于通过校验；
#   Actor 的权重来自 Learner（gRPC），不会从 output_dir 覆盖你的 env 配置，因为 --config_path 显式指定了本配置。
import json
with open(config_path, 'r') as f:
    config = json.load(f)

out_dir = config.get('output_dir')
out_dir_abs = os.path.abspath(out_dir) if out_dir else None

# [ZELANDO_MOD] 若设置 HIL_CLEAR_ONLINE_DATA=1，则清空此前在线 RL 数据目录，从现在起正式收集
_dataset_dir = os.path.join(out_dir_abs, "dataset") if out_dir_abs else None
if os.environ.get("HIL_CLEAR_ONLINE_DATA") == "1" and _dataset_dir and os.path.isdir(_dataset_dir):
    try:
        import shutil
        shutil.rmtree(_dataset_dir)
        print("[HIL-SERL] 已清空此前在线 RL 数据目录（HIL_CLEAR_ONLINE_DATA=1），从本回合起正式收集。若 Learner 已在运行，建议重启 Learner 以便从空 buffer 开始。")
    except Exception as e:
        print("[HIL-SERL] 清空在线数据目录失败:", e)

# 使用本配置 + resume=true，既保留 IK/URDF，又通过 “output_dir 已存在” 的校验。
# 必须用 --config_path= 形式，否则 validate 里 parse_arg("config_path") 可能拿不到。
sys.argv = ['actor', f'--config_path={os.path.abspath(config_path)}', '--resume=true']
if out_dir_abs:
    sys.argv.append(f'--output_dir={out_dir_abs}')

# 运行 actor
from lerobot.rl.actor import actor_cli
actor_cli()
