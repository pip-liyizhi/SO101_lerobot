#!/usr/bin/env python3
"""
从 hir-serl 的 9 个 round 合并为单一数据集，统一为标准：
- 图像 key: base_0_rgb -> top, left_wrist_0_rgb -> side, right_wrist_0_rgb -> front
- 分辨率: 224x224 -> 128x128
- state/action: 取前 6 维（与 HIL-SERL 的 front/side/top、state[6]、action[6] 一致）

因源 data parquet 为 float64 与 info 的 float32 不兼容，本脚本直接用 pandas 读 parquet、
按 timestamp 从视频解码帧，再写入 ReplayBuffer 并 to_lerobot_dataset，避免 LeRobotDataset 的 schema 校验。
"""

import json
import os
import sys
import time
from pathlib import Path

import warnings
warnings.filterwarnings("ignore", category=UserWarning)

import pandas as pd
import torch
import torch.nn.functional as F

# 确保在项目根下可导入 lerobot
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
Path(__file__).resolve().parents[2]

HIR_SERL_ROOT = Path("/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/hir-serl")
OUT_REPO_ID = "seeedstudio123/hir_serl_9rounds_128"
OUT_ROOT = Path("/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/hir_serl_9rounds_128").resolve()
LOCK_FILE = Path("/tmp/merge_hir_serl_9rounds_128.lock")
TARGET_SIZE = (128, 128)
DECODE_CHUNK = 128  # 每批解码帧数，避免单次解码过多
STATE_KEYS = [
    "observation.images.front",
    "observation.images.side",
    "observation.images.top",
    "observation.state",
]
# 源视频 key -> 目标 state key
KEY_MAP = {
    "observation.images.base_0_rgb": "observation.images.top",
    "observation.images.left_wrist_0_rgb": "observation.images.side",
    "observation.images.right_wrist_0_rgb": "observation.images.front",
}

def _to_tensor(v):
    if isinstance(v, torch.Tensor):
        return v.float()
    if hasattr(v, "__iter__") and not isinstance(v, (str, bytes)):
        return torch.tensor(v, dtype=torch.float32)
    return torch.tensor([v], dtype=torch.float32)


def _decode_and_resize(video_path, timestamps, target_size, chunk_size=DECODE_CHUNK):
    """按批解码并立即resize，返回 (N,C,H,W) 的 tensor，节省内存。"""
    from lerobot.datasets.video_utils import decode_video_frames

    out = []
    # 确保 timestamps 是 list
    if not isinstance(timestamps, list):
        timestamps = list(timestamps)
    
    for i in range(0, len(timestamps), chunk_size):
        ts = timestamps[i : i + chunk_size]
        f = decode_video_frames(Path(video_path), ts, tolerance_s=1e-4, backend="pyav")
        
        # 转换为 float 并归一化
        if f.dtype == torch.uint8:
            f = f.float() / 255.0
        
        # 确保是 (N, C, H, W)
        if f.dim() == 3:
            f = f.unsqueeze(0)
            
        # 立即 resize
        if f.shape[-2] != target_size[0] or f.shape[-1] != target_size[1]:
            f = F.interpolate(f, size=target_size, mode="bilinear", align_corners=False)
            
        out.append(f)
        
    if not out:
        return None
    return torch.cat(out, dim=0)


def _load_round_data_into_buffer(rp: Path, key_map: dict, target_size: tuple, fps: float, buffer):
    """流式处理 round 数据并写入 buffer，避免内存积压。"""
    
    data_dir = rp / "data"
    pq_paths = sorted(data_dir.glob("*/*.parquet"))
    if not pq_paths:
        return 0
    
    # 读取所有 metadata
    df = pd.concat([pd.read_parquet(p) for p in pq_paths], ignore_index=True)
    df = df.sort_values("index").reset_index(drop=True)
    n = len(df)
    
    # 标记 done
    last_frame = df.groupby("episode_index")["frame_index"].transform("max")
    df["_done"] = df["frame_index"] == last_frame
    
    # 准备视频路径
    video_paths = {}
    for old_key, new_key in key_map.items():
        video_dir = rp / "videos" / old_key
        if not video_dir.exists():
            continue
        mp4_files = sorted(video_dir.glob("*/*.mp4"))
        if mp4_files:
            video_paths[new_key] = mp4_files[0]
            
    if not video_paths:
        return 0

    # 分块处理以节省内存
    # 每次处理 PROCESSING_CHUNK 帧
    PROCESSING_CHUNK = 200
    total_added = 0
    
    import gc
    
    for start_idx in range(0, n, PROCESSING_CHUNK):
        end_idx = min(start_idx + PROCESSING_CHUNK, n)
        
        # 需要的 timestamps: 当前块的所有帧 + 下一帧(用于 next_state)
        # 注意: 如果是 done，不需要下一帧，但为了简单，可以多读一帧，或者判断
        # 简单起见，读取 start_idx 到 end_idx (不包含 end_idx+1)，但 next_state 需要 i+1
        # 所以我们需要读取 start_idx 到 end_idx+1 (如果存在)
        
        # 实际需要解码的索引范围
        decode_end = min(end_idx + 1, n)
        ts_indices = range(start_idx, decode_end)
        timestamps = df.iloc[ts_indices]["timestamp"].astype(float).tolist()
        
        # 解码这一块的所有视频帧
        chunk_images = {}
        for new_key, v_path in video_paths.items():
            chunk_images[new_key] = _decode_and_resize(v_path, timestamps, target_size)
            
        # 写入 buffer
        for i in range(start_idx, end_idx):
            rel_i = i - start_idx
            
            # 构建 state
            state = {}
            for new_key, imgs in chunk_images.items():
                if imgs is not None and rel_i < len(imgs):
                    state[new_key] = imgs[rel_i].clone()
            
            obs = df.iloc[i]["observation.state"]
            state["observation.state"] = _to_tensor(obs)[:6]
            
            action = _to_tensor(df.iloc[i]["action"])[:6]
            reward = 0.0
            done = bool(df.iloc[i]["_done"])
            
            # 构建 next_state
            if not done and i + 1 < n:
                next_state = {}
                rel_next = rel_i + 1
                for new_key, imgs in chunk_images.items():
                    if imgs is not None and rel_next < len(imgs):
                        next_state[new_key] = imgs[rel_next].clone()
                
                next_obs = df.iloc[i + 1]["observation.state"]
                next_state["observation.state"] = _to_tensor(next_obs)[:6]
            else:
                next_state = {k: v.clone() for k, v in state.items()}
                
            buffer.add(
                state=state,
                action=action,
                reward=reward,
                next_state=next_state,
                done=done,
                truncated=False,
                complementary_info=None,
            )
            total_added += 1
            
        # 显式释放显存/内存
        del chunk_images
        gc.collect()
        
    return total_added


def _acquire_lock():
    """单进程锁：已有进程在跑则退出。"""
    if LOCK_FILE.exists():
        try:
            pid = int(LOCK_FILE.read_text().strip())
            if pid != os.getpid():
                try:
                    os.kill(pid, 0)
                except OSError:
                    pass
                else:
                    print(f"已有合并进程在运行 (PID={pid})，本进程退出。")
                    return False
        except (ValueError, OSError):
            pass
        LOCK_FILE.unlink(missing_ok=True)
    LOCK_FILE.write_text(str(os.getpid()))
    return True


def _release_lock():
    if LOCK_FILE.exists() and LOCK_FILE.read_text().strip() == str(os.getpid()):
        LOCK_FILE.unlink(missing_ok=True)


def _ensure_output_dir_removed():
    """写入前彻底清理输出目录，避免 FileExistsError。"""
    import shutil
    out = OUT_ROOT.resolve()
    for _ in range(6):
        if not out.exists():
            return
        print(f"清理旧目录: {out}")
        shutil.rmtree(out, ignore_errors=True)
        time.sleep(0.4)
    if out.exists():
        raise RuntimeError(f"无法清理输出目录，请手动删除: {out}")


def main():
    from lerobot.rl.buffer import ReplayBuffer

    if not _acquire_lock():
        return 2

    try:
        return _main_impl(ReplayBuffer)
    finally:
        _release_lock()


def _main_impl(ReplayBuffer):
    print("=" * 60)
    print("合并 hir-serl 9 rounds → 统一 128x128, front/side/top")
    print("=" * 60)
    print(f"源目录: {HIR_SERL_ROOT}")
    print(f"输出: {OUT_REPO_ID} @ {OUT_ROOT}")
    print(f"图像尺寸: {TARGET_SIZE}")
    print()

    rounds = [f"my_dataset_round_{i:03d}" for i in range(1, 10)]
    existing = [HIR_SERL_ROOT / r for r in rounds if (HIR_SERL_ROOT / r).exists()]
    if not existing:
        print("未找到任一 round，请确认路径:", HIR_SERL_ROOT)
        return 1

    print(f"找到 {len(existing)} 个 round，开始合并...")
    buffer = ReplayBuffer(
        capacity=500_000,
        device="cpu",
        state_keys=STATE_KEYS,
        storage_device="cpu",
        optimize_memory=True,
    )

    for rp in existing:
        print(f"  加载 {rp.name} ...")
        count = _load_round_data_into_buffer(rp, KEY_MAP, TARGET_SIZE, fps=30.0, buffer=buffer)
        print(f"    -> {count} 帧")
    print(f"缓冲总帧数: {len(buffer)}")
    if len(buffer) == 0:
        print("无数据，退出")
        return 1

    # 写入前彻底清理输出目录，避免 LeRobotDataset.create 的 exist_ok=False 报 FileExistsError
    _ensure_output_dir_removed()
    print(f"写入数据集: {OUT_REPO_ID} @ {OUT_ROOT} ...")
    ds_out = buffer.to_lerobot_dataset(
        repo_id=OUT_REPO_ID, fps=10, root=str(OUT_ROOT), task_name="put_tomato_in_blue_cup"
    )
    print("完成:", ds_out.root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
