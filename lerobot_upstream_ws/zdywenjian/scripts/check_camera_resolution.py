#!/usr/bin/env python3
"""
检查摄像头是否支持 640x480 分辨率
"""

import cv2

def check_camera(index=0):
    print(f"检查摄像头 {index}...")
    cap = cv2.VideoCapture(index)
    
    if not cap.isOpened():
        print(f"  ✗ 摄像头 {index} 无法打开")
        return False
    
    print(f"  ✓ 摄像头 {index} 可打开")
    
    # 获取默认分辨率
    default_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    default_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"  默认分辨率: {default_width}x{default_height}")
    
    # 尝试设置 640x480
    print(f"  尝试设置 640x480...")
    width_success = cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    height_success = cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    actual_width = int(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)))
    actual_height = int(round(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    
    print(f"  设置结果: width_success={width_success}, height_success={height_success}")
    print(f"  实际分辨率: {actual_width}x{actual_height}")
    
    if width_success and height_success and actual_width == 640 and actual_height == 480:
        print(f"  ✓ 摄像头支持 640x480")
        cap.release()
        return True
    else:
        print(f"  ✗ 摄像头不支持 640x480（实际: {actual_width}x{actual_height}）")
        cap.release()
        return False

if __name__ == "__main__":
    check_camera(0)
