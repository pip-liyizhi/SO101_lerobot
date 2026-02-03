#!/usr/bin/env python3
"""
从合并后数据集的 data parquet 重算 observation.state 和 action 的 min/max/mean/std（32 维），
覆盖 meta/stats.json 中对应项，使 normalizer 与数据一致。
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

AGGREGATED_ROOT = Path(
    "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion/diffusion_aggregated_9rounds"
)
STATS_PATH = AGGREGATED_ROOT / "meta" / "stats.json"
DATA_DIR = AGGREGATED_ROOT / "data"


def vec_stats(arr: np.ndarray) -> dict:
    """arr: (N, D) -> min, max, mean, std as list of list for LeRobot stats."""
    min_ = arr.min(axis=0).tolist()
    max_ = arr.max(axis=0).tolist()
    mean_ = arr.mean(axis=0).tolist()
    std_ = arr.std(axis=0)
    std_ = np.where(std_ < 1e-8, 1.0, std_).tolist()
    count = int(len(arr))
    return {
        "min": [min_],
        "max": [max_],
        "mean": [mean_],
        "std": [std_],
        "count": [count],
        "q01": [np.percentile(arr, 1, axis=0).tolist()],
        "q10": [np.percentile(arr, 10, axis=0).tolist()],
        "q50": [np.percentile(arr, 50, axis=0).tolist()],
        "q90": [np.percentile(arr, 90, axis=0).tolist()],
        "q99": [np.percentile(arr, 99, axis=0).tolist()],
    }


def main():
    parquet_files = sorted(DATA_DIR.rglob("*.parquet"))
    if not parquet_files:
        print("No parquet files in", DATA_DIR)
        return

    state_list = []
    action_list = []
    for pq in parquet_files:
        df = pd.read_parquet(pq)
        for _, row in df.iterrows():
            s = row.get("observation.state")
            a = row.get("action")
            if s is not None:
                state_list.append(np.asarray(s).flatten())
            if a is not None:
                action_list.append(np.asarray(a).flatten())

    state_arr = np.array(state_list)
    action_arr = np.array(action_list)
    print("observation.state shape:", state_arr.shape)
    print("action shape:", action_arr.shape)

    with open(STATS_PATH) as f:
        stats = json.load(f)

    stats["observation.state"] = vec_stats(state_arr)
    stats["action"] = vec_stats(action_arr)

    with open(STATS_PATH, "w") as f:
        json.dump(stats, f, indent=4)

    print("Updated observation.state and action stats in", STATS_PATH)


if __name__ == "__main__":
    main()
