#!/usr/bin/env python3
"""删除本地数据集的最后 N 条回合（坏数据），并更新 meta 与 stats。"""
import json
import sys
from pathlib import Path

# 确保能 import lerobot
ws = Path(__file__).resolve().parents[1].parent
sys.path.insert(0, str(ws))

import numpy as np
import pyarrow.parquet as pq

# 使用 venv 的 lerobot
from lerobot.datasets.compute_stats import DEFAULT_QUANTILES, aggregate_stats, get_feature_stats
from lerobot.datasets.utils import load_info, write_info, write_stats

def main():
    root = Path.home() / ".cache/huggingface/lerobot/local/so100_reward_data_60ep_2"
    n_remove = 10  # 删除最后 10 条
    if len(sys.argv) >= 2:
        n_remove = int(sys.argv[1])
    if len(sys.argv) >= 3:
        root = Path(sys.argv[2])

    data_dir = root / "data/chunk-000"
    meta_ep_dir = root / "meta/episodes/chunk-000"
    info_path = root / "meta/info.json"
    stats_path = root / "meta/stats.json"

    info = json.loads(info_path.read_text())
    total_episodes = info["total_episodes"]
    keep = total_episodes - n_remove
    if keep <= 0:
        print("保留回合数 <= 0，退出")
        return

    # 1) 删除最后 n_remove 条对应的 data 文件
    for i in range(keep, total_episodes):
        p = data_dir / f"file-{i:03d}.parquet"
        if p.exists():
            p.unlink()
            print(f"  已删除 data: {p.name}")
    # 2) 删除 meta/episodes 中对应最后一组的 file（每 10 条一个 file）
    # 本数据集 file-000=ep0-9, file-010=ep10-19, ..., file-050=ep50-59
    ep_file_idx = (keep // 10) * 10  # 若 keep=50，则 50，即要删 file-050.parquet
    if ep_file_idx < total_episodes:
        ep_p = meta_ep_dir / f"file-{ep_file_idx:03d}.parquet"
        if ep_p.exists():
            ep_p.unlink()
            print(f"  已删除 meta/episodes: {ep_p.name}")

    # 3) 计算保留的总帧数并更新 info.json
    total_frames = 0
    for i in range(keep):
        p = data_dir / f"file-{i:03d}.parquet"
        if p.exists():
            t = pq.read_table(p)
            total_frames += len(t)
    info["total_episodes"] = keep
    info["total_frames"] = total_frames
    info["splits"] = {"train": f"0:{keep}"}
    write_info(info, root)
    print(f"  已更新 info.json: total_episodes={keep}, total_frames={total_frames}")

    # 4) 仅基于 50 个 data parquet 重新计算数值型特征的 stats（不解码 video）
    features = info["features"]
    stats_list = []
    for ep_idx in range(keep):
        p = data_dir / f"file-{ep_idx:03d}.parquet"
        if not p.exists():
            continue
        df = pq.read_table(p).to_pandas()
        ep_stats = {}
        for key in features:
            if key in ["observation.images.front", "observation.images.side"]:
                continue  # 不解码 video，沿用旧 stats 中该 key
            if key not in df.columns:
                continue
            col = df[key]
            if col.dtype == object or col.dtype.name == "string":
                continue
            data = np.stack(col.map(lambda x: np.array(x).flatten() if hasattr(x, "__iter__") and not isinstance(x, str) else np.array([x])))
            if data.size == 0:
                continue
            if data.ndim == 1:
                data = data.reshape(-1, 1)
            ep_stats[key] = get_feature_stats(
                data, axis=0, keepdims=(data.shape[1] == 1), quantile_list=DEFAULT_QUANTILES
            )
        if ep_stats:
            stats_list.append(ep_stats)
    if not stats_list:
        print("  未计算到任何 episode stats，跳过写 stats.json")
    else:
        new_stats = aggregate_stats(stats_list)
        # 若原 stats 中有 observation.images.*，保留旧值（否则训练可能报缺 key）
        if stats_path.exists():
            old = json.loads(stats_path.read_text())
            for k in list(old.keys()):
                if "observation.images" in k and k not in new_stats:
                    # 反序列化为 numpy 再塞回 new_stats 较麻烦，这里直接保留整份 old 中 image 的 key
                    try:
                        v = old[k]
                        new_stats[k] = {kk: np.array(vv) if not isinstance(vv, list) or (isinstance(vv, list) and len(vv) > 0 and isinstance(vv[0], (list, int, float))) else vv for kk, vv in v.items()}
                    except Exception:
                        pass
        write_stats(new_stats, root)
        print("  已重新计算并写入 stats.json（不含 video 重算，image 沿用旧值）")

    print("完成。当前数据集回合数:", keep)


if __name__ == "__main__":
    main()
