#!/usr/bin/env python3
"""
测试摄像头是否能正常打开
使用与 Pi0.5 推理代码相同的逻辑
"""

import cv2
import sys
import argparse
import time


def test_camera(
    camera_index: int = 0,
    camera_width: int = 640,
    camera_height: int = 480,
    camera_fps: int = 30,
    test_duration: float = 5.0
):
    """
    测试摄像头是否能正常打开和读取图像
    
    Args:
        camera_index: 摄像头索引
        camera_width: 摄像头宽度
        camera_height: 摄像头高度
        camera_fps: 摄像头帧率
        test_duration: 测试持续时间（秒）
    """
    print("=" * 70)
    print("摄像头测试")
    print("=" * 70)
    print(f"摄像头索引: {camera_index}")
    print(f"目标分辨率: {camera_width}x{camera_height}")
    print(f"目标帧率: {camera_fps} fps")
    print(f"测试时长: {test_duration} 秒")
    print("=" * 70)
    
    # 测试打开摄像头
    print("\n[1/4] 尝试打开摄像头...")
    try:
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            print(f"✗ 错误: 摄像头 {camera_index} 无法打开")
            return False
        print(f"✓ 摄像头 {camera_index} 已打开")
    except Exception as e:
        print(f"✗ 错误: 打开摄像头时出错: {e}")
        return False
    
    # 测试设置分辨率
    print("\n[2/4] 测试设置分辨率...")
    try:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_height)
        actual_width = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
        actual_height = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        
        print(f"  目标分辨率: {camera_width}x{camera_height}")
        print(f"  实际分辨率: {actual_width}x{actual_height}")
        
        if actual_width != camera_width or actual_height != camera_height:
            print(f"  ⚠ 警告: 摄像头不支持目标分辨率，实际: {actual_width}x{actual_height}")
        else:
            print(f"  ✓ 分辨率设置成功")
    except Exception as e:
        print(f"  ✗ 错误: 设置分辨率时出错: {e}")
        cap.release()
        return False
    
    # 测试读取图像
    print("\n[3/4] 测试读取图像...")
    try:
        ret, frame = cap.read()
        if not ret:
            print(f"  ✗ 错误: 无法读取图像")
            cap.release()
            return False
        
        print(f"  ✓ 成功读取图像")
        print(f"    图像尺寸: {frame.shape}")
        print(f"    图像类型: {frame.dtype}")
        
        # 检查图像尺寸
        h, w = frame.shape[:2]
        if h != actual_height or w != actual_width:
            print(f"  ⚠ 警告: 读取的图像尺寸 ({w}x{h}) 与设置的分辨率 ({actual_width}x{actual_height}) 不一致")
    except Exception as e:
        print(f"  ✗ 错误: 读取图像时出错: {e}")
        cap.release()
        return False
    
    # 测试连续读取（模拟实际使用）
    print(f"\n[4/4] 测试连续读取图像 ({test_duration} 秒)...")
    try:
        frame_count = 0
        start_time = time.time()
        last_time = start_time
        
        while time.time() - start_time < test_duration:
            ret, frame = cap.read()
            if not ret:
                print(f"  ✗ 错误: 在第 {frame_count} 帧时读取失败")
                break
            
            frame_count += 1
            current_time = time.time()
            
            # 每秒打印一次进度
            if current_time - last_time >= 1.0:
                elapsed = current_time - start_time
                fps = frame_count / elapsed
                print(f"  已读取 {frame_count} 帧，平均帧率: {fps:.1f} fps", end='\r')
                last_time = current_time
        
        elapsed = time.time() - start_time
        actual_fps = frame_count / elapsed if elapsed > 0 else 0
        
        print(f"\n  ✓ 连续读取测试完成")
        print(f"    总帧数: {frame_count}")
        print(f"    总时长: {elapsed:.2f} 秒")
        print(f"    平均帧率: {actual_fps:.1f} fps")
        
        if actual_fps < camera_fps * 0.5:
            print(f"  ⚠ 警告: 实际帧率 ({actual_fps:.1f} fps) 远低于目标帧率 ({camera_fps} fps)")
        
    except KeyboardInterrupt:
        print(f"\n  ⚠ 测试被用户中断")
    except Exception as e:
        print(f"  ✗ 错误: 连续读取时出错: {e}")
        cap.release()
        return False
    
    # 释放摄像头
    print("\n释放摄像头...")
    cap.release()
    print("✓ 摄像头已释放")
    
    print("\n" + "=" * 70)
    print("✓ 摄像头测试通过！")
    print("=" * 70)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="测试摄像头是否能正常打开",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 测试默认摄像头（索引 0）
  python my_scripts/test_camera.py

  # 测试指定摄像头
  python my_scripts/test_camera.py --camera_index 1

  # 测试指定分辨率
  python my_scripts/test_camera.py --camera_width 1280 --camera_height 720
        """
    )
    
    parser.add_argument(
        "--camera_index",
        type=int,
        default=0,
        help="摄像头索引（默认: 0）"
    )
    parser.add_argument(
        "--camera_width",
        type=int,
        default=640,
        help="摄像头宽度（默认: 640）"
    )
    parser.add_argument(
        "--camera_height",
        type=int,
        default=480,
        help="摄像头高度（默认: 480）"
    )
    parser.add_argument(
        "--camera_fps",
        type=int,
        default=30,
        help="摄像头帧率（默认: 30）"
    )
    parser.add_argument(
        "--test_duration",
        type=float,
        default=5.0,
        help="测试持续时间（秒，默认: 5.0）"
    )
    
    args = parser.parse_args()
    
    success = test_camera(
        camera_index=args.camera_index,
        camera_width=args.camera_width,
        camera_height=args.camera_height,
        camera_fps=args.camera_fps,
        test_duration=args.test_duration
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
