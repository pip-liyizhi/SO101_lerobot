#!/usr/bin/env python
"""
将 LeRobot 数据集中的图像统一 resize 为 128x128 并写入新数据集。
新数据集存的是 128x128 视频，训练时无需再做 resize，可加快加载与训练。
用法:
  cd /home/leaprobotics002/project/lerobot_upstream_ws
  python HIL-serl2/scripts/resize_dataset_to_128.py --root /path/to/hil_all_rounds [--output-root /path/to/hil_all_rounds_128]
"""
import argparse
from pathlib import Path

from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.rl.crop_dataset_roi import convert_lerobot_dataset_to_cropped_lerobot_dataset


def get_image_keys_and_full_crop_params(dataset: LeRobotDataset):
    """从首帧得到所有图像 key 及「整图」crop 参数 (0,0,H,W)，用于仅 resize 不裁剪。"""
    row = dataset[0]
    crop_params = {}
    for k, v in row.items():
        if "image" not in k or not hasattr(v, "shape"):
            continue
        if v.dim() == 3:  # (C, H, W)
            h, w = v.shape[1], v.shape[2]
            crop_params[k] = (0, 0, h, w)
    return crop_params


def main():
    parser = argparse.ArgumentParser(description="将数据集图像 resize 为 128x128 并写入新数据集")
    parser.add_argument("--repo-id", type=str, default="seeedstudio123/hil_all_rounds")
    parser.add_argument("--root", type=str, required=True, help="原数据集根目录，如 .../hil_all_rounds")
    parser.add_argument("--output-root", type=str, default=None, help="新数据集根目录，默认在 root 同级下 hil_all_rounds_128")
    parser.add_argument("--task", type=str, default="", help="任务描述")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.exists():
        raise FileNotFoundError(f"数据集根目录不存在: {root}")

    output_root = args.output_root
    if output_root is None:
        output_root = str(root.parent / (root.name + "_128"))
    output_root = Path(output_root).resolve()
    output_root.mkdir(parents=True, exist_ok=True)

    # 新 repo_id：本地目录名
    new_repo_id = output_root.name

    print(f"加载原数据集: repo_id={args.repo_id}, root={root}")
    dataset = LeRobotDataset(repo_id=args.repo_id, root=str(root))
    n = len(dataset)
    print(f"总帧数: {n}")

    crop_params = get_image_keys_and_full_crop_params(dataset)
    if not crop_params:
        raise RuntimeError("未找到图像 key，请确认数据集包含 observation.images.*")
    print("图像 key 及整图 crop (仅用于 resize):", crop_params)

    print(f"开始转换，输出: {output_root}，目标尺寸 128x128")
    new_dataset = convert_lerobot_dataset_to_cropped_lerobot_dataset(
        original_dataset=dataset,
        crop_params_dict=crop_params,
        new_repo_id=new_repo_id,
        new_dataset_root=str(output_root),
        resize_size=(128, 128),
        push_to_hub=False,
        task=args.task,
    )
    print(f"完成。新数据集路径: {output_root}")
    print("训练时使用 config: configs/train_config_hil_all_rounds_pretrain_full_128.json")
    print("（该配置已指向 hil_all_rounds_128；pipeline 仍保留 resize [128,128]，对 128 图做恒等，很快。）")


if __name__ == "__main__":
    main()
