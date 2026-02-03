#!/usr/bin/env python3
"""查看本地 HIL 数据集的条数、夹爪 0/1、运动轨迹样本。"""
import sys
from pathlib import Path

# 确保能 import lerobot
ws = Path(__file__).resolve().parents[1].parent  # lerobot_upstream_ws
sys.path.insert(0, str(ws))

from lerobot.datasets.lerobot_dataset import LeRobotDataset

def main():
    root = Path.home() / ".cache/huggingface/lerobot"
    repos = sys.argv[1:] if len(sys.argv) > 1 else ["local/so100_reward_data", "local/so100_reward_data_v2"]
    for repo_id in repos:
        path = root / repo_id.replace("/", "/")
        if not path.exists():
            print(f"[跳过] {repo_id} 路径不存在: {path}")
            continue
        print("=" * 60)
        print(f"数据集: {repo_id}")
        print("=" * 60)
        try:
            ds = LeRobotDataset(repo_id=repo_id, root=str(root))
        except Exception as e:
            print(f"加载失败: {e}")
            continue
        n_ep = ds.num_episodes
        total = len(ds)
        print(f"  回合数(条): {n_ep}")
        print(f"  总帧数:     {total}")

        # 夹爪列: action 的最后一维
        grippers = []
        actions = []
        states = []
        for i in range(min(500, total)):  # 前 500 帧或全部
            row = ds[i]
            act = row.get("action")
            if act is not None:
                if hasattr(act, "numpy"):
                    act = act.numpy()
                actions.append(act)
                if len(act.shape) >= 1:
                    g = float(act.flat[-1])
                    grippers.append(g)
            obs = row.get("observation.state")
            if obs is not None:
                if hasattr(obs, "numpy"):
                    obs = obs.numpy()
                states.append(obs)

        uniq_g = sorted(set(round(g, 4) for g in grippers))
        print(f"  夹爪取值(前500帧): {uniq_g}")
        if 0 in uniq_g or 0.0 in uniq_g:
            print("  -> 包含 0 (夹爪关)")
        if 1 in uniq_g or 1.0 in uniq_g:
            print("  -> 包含 1 (夹爪开)")

        # 运动轨迹样本：每个回合取前 3 帧 + 最后 2 帧的 action 与 observation.state
        print("\n  运动轨迹样本 (action=[delta_x, delta_y, delta_z, gripper], observation.state=6维关节):")
        shown = 0
        for ep in range(min(3, n_ep)):
            indices = [i for i in range(total) if ds.hf_dataset["episode_index"][i] == ep]
            if not indices:
                continue
            for idx in indices[:3] + indices[-2:]:
                if idx in indices[-2:] and indices[-2:] != indices[:2]:
                    pass
                row = ds[idx]
                act = row.get("action")
                state = row.get("observation.state")
                if hasattr(act, "numpy"):
                    act = act.numpy()
                if hasattr(state, "numpy"):
                    state = state.numpy()
                act_str = list(act.flat) if act is not None else []
                state_str = list(state.flat) if state is not None else []
                print(f"    episode={ep} index={idx} action={act_str} state(前3维)={state_str[:3]}")
                shown += 1
                if shown >= 20:
                    break
            if shown >= 20:
                break
        print()

if __name__ == "__main__":
    main()
