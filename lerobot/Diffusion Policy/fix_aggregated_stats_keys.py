#!/usr/bin/env python3
"""
将合并后数据集的 meta/stats.json 中的 front/side/top 键名改为 base_0_rgb/left_wrist_0_rgb/right_wrist_0_rgb，
与 info.json 的 features 一致，以便训练时 use_imagenet_stats 能正确找到 camera_keys。
"""

import json
from pathlib import Path

AGGREGATED_STATS = Path(
    "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion/diffusion_aggregated_9rounds/meta/stats.json"
)

STATS_OLD_TO_NEW = {
    "observation.images.front": "observation.images.right_wrist_0_rgb",
    "observation.images.side": "observation.images.left_wrist_0_rgb",
    "observation.images.top": "observation.images.base_0_rgb",
}


def main():
    if not AGGREGATED_STATS.exists():
        print("Stats file not found:", AGGREGATED_STATS)
        return
    with open(AGGREGATED_STATS) as f:
        stats = json.load(f)
    new_stats = {}
    for k, v in stats.items():
        new_k = STATS_OLD_TO_NEW.get(k, k)
        new_stats[new_k] = v
    with open(AGGREGATED_STATS, "w") as f:
        json.dump(new_stats, f, indent=4)
    print("Fixed stats keys:", list(new_stats.keys())[:10], "...")


if __name__ == "__main__":
    main()
