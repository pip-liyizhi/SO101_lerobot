#!/usr/bin/env python3
"""
将数据集中的PNG图像转换为MP4视频
用于处理推理时保存的PNG格式数据
"""

import sys
import glob
from pathlib import Path

# 添加lerobot路径
sys.path.insert(0, str(Path(__file__).parent.parent / "venv_gpu" / "lib" / "python3.12" / "site-packages"))

from lerobot.datasets.video_utils import encode_video_frames

def convert_dataset_images_to_video(dataset_path: str, fps: int = 30):
    """
    将数据集中的PNG图像转换为MP4视频
    
    Args:
        dataset_path: 数据集路径，如 "/home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/eval_inference_tmp"
        fps: 视频帧率，默认30
    """
    dataset_path = Path(dataset_path)
    images_dir = dataset_path / "images"
    
    print("=" * 60)
    print("PNG图像转MP4视频")
    print("=" * 60)
    print(f"数据集路径: {dataset_path}")
    print(f"FPS: {fps}")
    print("=" * 60)
    
    if not images_dir.exists():
        print(f"❌ 未找到images目录: {images_dir}")
        return
    
    # 查找所有摄像头目录
    camera_dirs = [d for d in images_dir.iterdir() if d.is_dir() and d.name.startswith("observation.images.")]
    
    if not camera_dirs:
        print(f"❌ 未找到摄像头目录")
        return
    
    print(f"\n找到 {len(camera_dirs)} 个摄像头目录")
    
    # 为每个摄像头和每个回合编码视频
    total_videos = 0
    for camera_dir in camera_dirs:
        camera_name = camera_dir.name
        print(f"\n处理摄像头: {camera_name}")
        
        # 查找所有回合目录
        episode_dirs = [d for d in camera_dir.iterdir() if d.is_dir() and d.name.startswith("episode-")]
        
        for episode_dir in episode_dirs:
            episode_name = episode_dir.name
            print(f"  处理回合: {episode_name}")
            
            # 检查是否有PNG文件
            png_files = sorted(glob.glob(str(episode_dir / "frame-*.png")))
            if not png_files:
                print(f"    ⏭️  跳过（无PNG文件）")
                continue
            
            print(f"    找到 {len(png_files)} 个PNG文件")
            
            # 创建视频输出路径
            videos_dir = dataset_path / "videos" / camera_name / "chunk-000"
            videos_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成视频文件名（基于回合索引）
            episode_idx = int(episode_name.split("-")[-1])
            video_filename = f"file-{episode_idx:03d}.mp4"
            video_path = videos_dir / video_filename
            
            # 如果视频已存在，询问是否覆盖
            if video_path.exists():
                print(f"    ⚠️  视频文件已存在: {video_path}")
                response = input(f"    是否覆盖？(y/N): ").strip().lower()
                if response != 'y':
                    print(f"    ⏭️  跳过")
                    continue
            
            # 编码视频
            try:
                print(f"    正在编码视频: {video_path}")
                encode_video_frames(
                    imgs_dir=episode_dir,
                    video_path=video_path,
                    fps=fps,
                    vcodec="h264",  # 使用h264编码，兼容性好
                    overwrite=True
                )
                print(f"    ✅ 完成: {video_path}")
                total_videos += 1
            except Exception as e:
                print(f"    ❌ 编码失败: {e}")
                import traceback
                traceback.print_exc()
    
    print("\n" + "=" * 60)
    print(f"✅ 转换完成！共生成 {total_videos} 个视频文件")
    print("=" * 60)
    print(f"视频文件保存在: {dataset_path / 'videos'}")
    
    # 统计结果
    videos_dir = dataset_path / "videos"
    if videos_dir.exists():
        video_files = list(videos_dir.rglob("*.mp4"))
        print(f"总视频文件数: {len(video_files)}")
        
        # 计算视频总大小
        total_size = sum(f.stat().st_size for f in video_files)
        total_size_gb = total_size / (1024**3)
        print(f"视频总大小: {total_size_gb:.2f} GB")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python convert_images_to_video.py <数据集路径> [FPS]")
        print("示例: python convert_images_to_video.py /home/leaprobotics002/.cache/huggingface/lerobot/seeedstudio123/eval_inference_tmp 30")
        sys.exit(1)
    
    dataset_path = sys.argv[1]
    fps = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    convert_dataset_images_to_video(dataset_path, fps)
