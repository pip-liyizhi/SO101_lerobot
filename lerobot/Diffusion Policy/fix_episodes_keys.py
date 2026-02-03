#!/usr/bin/env python3
"""
将 9 个 diffusion 数据集的 episodes 列名从 front/side/top 统一为 base_0_rgb/left_wrist_0_rgb/right_wrist_0_rgb，
与 info.json 和 videos/ 目录一致，以便 aggregate 和训练能正确加载。
"""

from pathlib import Path
import pandas as pd

CACHE_BASE = Path("/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/diffusion")

# episodes 里是 front/side/top，要改成与 info 和 videos 一致的 key
OLD_TO_NEW = {
    "observation.images.front": "observation.images.right_wrist_0_rgb",
    "observation.images.side": "observation.images.left_wrist_0_rgb",
    "observation.images.top": "observation.images.base_0_rgb",
}


def rename_columns(df: pd.DataFrame) -> pd.DataFrame:
    new_columns = []
    for c in df.columns:
        new_c = c
        for old, new in OLD_TO_NEW.items():
            if old in c:
                new_c = c.replace(old, new)
                break
        new_columns.append(new_c)
    df.columns = new_columns
    return df


def fix_round(round_dir: Path) -> None:
    episodes_dir = round_dir / "meta" / "episodes"
    if not episodes_dir.exists():
        return
    for parquet_path in episodes_dir.rglob("*.parquet"):
        df = pd.read_parquet(parquet_path)
        # 只处理包含 front/side/top 的列
        if any("observation.images.front" in str(c) or "observation.images.side" in str(c) or "observation.images.top" in str(c) for c in df.columns):
            df = rename_columns(df)
            df.to_parquet(parquet_path, index=False)
            print("Fixed:", parquet_path)


def main():
    for i in range(1, 10):
        round_dir = CACHE_BASE / f"my_dataset_round_00{i}"
        if round_dir.exists():
            fix_round(round_dir)
            print("Done round", i)
    print("All episodes keys fixed.")


if __name__ == "__main__":
    main()
