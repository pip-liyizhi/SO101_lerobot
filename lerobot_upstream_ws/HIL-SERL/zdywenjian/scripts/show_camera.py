#!/usr/bin/env python3
"""
打开并显示摄像头画面
"""

import sys
import cv2
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def list_cameras():
    """列出所有可用的摄像头"""
    print("正在检测摄像头...\n")
    available_cameras = []
    
    # 尝试打开前 10 个摄像头索引
    for i in range(10):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = int(cap.get(cv2.CAP_PROP_FPS))
                print(f"✓ 摄像头 {i}: {width}x{height} @ {fps}fps")
                available_cameras.append(i)
            cap.release()
    
    if not available_cameras:
        print("❌ 未找到可用的摄像头")
    else:
        print(f"\n找到 {len(available_cameras)} 个摄像头: {available_cameras}")
    
    return available_cameras


def show_camera(camera_index=0, width=640, height=480, save_path=None):
    """显示摄像头画面"""
    print(f"\n打开摄像头 {camera_index}...")
    
    # 检查是否有 GUI 支持
    try:
        # 尝试创建一个测试窗口来检查 GUI 支持
        test_img = cv2.imread('/dev/null')  # 这会失败，但我们只是测试
    except:
        pass
    
    # 检查是否有 GUI 支持
    has_gui = True
    try:
        test_window = cv2.namedWindow('test', cv2.WINDOW_NORMAL)
        cv2.destroyWindow('test')
    except:
        has_gui = False
        print("⚠️  OpenCV 没有 GUI 支持（可能是 opencv-python-headless）")
        print("   将使用保存图片模式\n")
    
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"❌ 无法打开摄像头 {camera_index}")
        return
    
    # 设置分辨率
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    
    # 获取实际分辨率
    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    
    print(f"摄像头参数: {actual_width}x{actual_height} @ {fps}fps")
    
    if has_gui:
        print("按 'q' 键退出\n")
    else:
        print("按 Ctrl+C 退出")
        print("图片将保存到当前目录（按空格键保存当前帧）\n")
    
    frame_count = 0
    
    try:
        while True:
            ret, frame = cap.read()
            
            if not ret:
                print("❌ 无法读取画面")
                break
            
            frame_count += 1
            
            # 在画面上显示信息
            info_text = f"Camera {camera_index} | Frame {frame_count} | {actual_width}x{actual_height}"
            cv2.putText(frame, info_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            if has_gui:
                # 显示画面
                cv2.imshow('Camera View', frame)
                
                # 按 'q' 退出
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
            else:
                # 无 GUI 模式：打印帧信息并保存图片
                if frame_count % 30 == 0:  # 每 30 帧打印一次
                    print(f"帧 {frame_count} | 分辨率: {actual_width}x{actual_height}", end='\r')
                
                # 保存第一帧和每 100 帧
                if frame_count == 1 or frame_count % 100 == 0:
                    filename = f"camera_frame_{frame_count:06d}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"\n已保存: {filename}")
                
                # 短暂延迟
                import time
                time.sleep(1.0 / fps if fps > 0 else 0.033)
                
    except KeyboardInterrupt:
        print("\n\n停止显示...")
    finally:
        cap.release()
        if has_gui:
            try:
                cv2.destroyAllWindows()
            except:
                pass
        print("摄像头已关闭")


def main():
    parser = argparse.ArgumentParser(description="打开并显示摄像头画面")
    parser.add_argument("--camera", "-c", type=int, default=0, help="摄像头索引（默认 0）")
    parser.add_argument("--width", type=int, default=640, help="画面宽度（默认 640）")
    parser.add_argument("--height", type=int, default=480, help="画面高度（默认 480）")
    parser.add_argument("--list", "-l", action="store_true", help="列出所有可用摄像头")
    parser.add_argument("--save", type=str, default=None, help="保存路径（无GUI时自动保存）")
    
    args = parser.parse_args()
    
    # 列出摄像头
    if args.list:
        available = list_cameras()
        if available:
            print(f"\n使用 --camera 参数指定摄像头索引，例如: --camera {available[0]}")
        return
    
    # 显示摄像头画面
    show_camera(args.camera, args.width, args.height, args.save)


if __name__ == "__main__":
    main()
