#!/usr/bin/env python3
"""
检查 Pi 0.5 部署环境
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "lerobot"))

def check_env():
    print("=" * 70)
    print("Pi 0.5 部署环境检查")
    print("=" * 70)
    
    issues = []
    warnings = []
    
    # 1. LeRobot
    try:
        import lerobot
        print("✓ LeRobot 已安装")
    except ImportError as e:
        print(f"✗ LeRobot 未安装: {e}")
        issues.append("LeRobot 未安装")
    
    # 2. PyTorch 和 CUDA
    try:
        import torch
        print(f"✓ PyTorch: {torch.__version__}")
        cuda_available = torch.cuda.is_available()
        print(f"  CUDA 可用: {cuda_available}")
        if cuda_available:
            print(f"  GPU: {torch.cuda.get_device_name(0)}")
        else:
            warnings.append("CUDA 不可用，推理会较慢")
    except ImportError:
        print("✗ PyTorch 未安装")
        issues.append("PyTorch 未安装")
    
    # 3. OpenCV
    try:
        import cv2
        print(f"✓ OpenCV: {cv2.__version__}")
    except ImportError:
        print("✗ OpenCV 未安装")
        issues.append("OpenCV 未安装")
    
    # 4. Pi 0.5 模型文件
    model_path = Path("lerobot/pi05_base")
    if model_path.exists():
        model_file = model_path / "model.safetensors"
        if model_file.exists():
            size_gb = model_file.stat().st_size / (1024**3)
            print(f"✓ Pi 0.5 模型已下载: {size_gb:.2f} GB")
        else:
            print("⚠ 模型目录存在但 model.safetensors 不存在")
            warnings.append("模型文件不完整")
    else:
        print("✗ 模型目录不存在")
        issues.append("Pi 0.5 模型未下载")
    
    # 5. CLI 工具
    import shutil
    tools = {
        'lerobot-record': '录制和推理',
        'lerobot-teleoperate': '遥操作',
        'lerobot-calibrate': '校准'
    }
    for tool, desc in tools.items():
        if shutil.which(tool):
            print(f"✓ {tool} 可用 ({desc})")
        else:
            print(f"✗ {tool} 不可用 ({desc})")
            issues.append(f"{tool} 不可用")
    
    # 6. Hugging Face Hub
    try:
        from huggingface_hub import whoami
        user = whoami()
        print(f"✓ Hugging Face Hub 已登录: {user}")
    except Exception:
        print("⚠ Hugging Face Hub 未登录（如果使用本地模型则不需要）")
        warnings.append("Hugging Face Hub 未登录")
    
    # 7. 硬件检查
    import os
    ports = []
    for port in ['/dev/ttyACM0', '/dev/ttyACM1', '/dev/ttyUSB0', '/dev/ttyUSB1']:
        if os.path.exists(port):
            ports.append(port)
    if ports:
        print(f"✓ 检测到串口设备: {', '.join(ports)}")
    else:
        print("⚠ 未检测到串口设备")
        warnings.append("未检测到机器人串口")
    
    # 8. 摄像头
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                print("✓ 摄像头 0 可用")
            else:
                print("⚠ 摄像头 0 无法读取画面")
                warnings.append("摄像头无法读取")
            cap.release()
        else:
            print("⚠ 摄像头 0 无法打开")
            warnings.append("摄像头无法打开")
    except Exception as e:
        print(f"⚠ 摄像头检查失败: {e}")
        warnings.append("摄像头检查失败")
    
    # 9. 校准文件
    calib_dir = Path.home() / ".cache/huggingface/lerobot/calibration/robots/so101_follower"
    if calib_dir.exists():
        calib_files = list(calib_dir.glob("*.json"))
        if calib_files:
            print(f"✓ 找到 {len(calib_files)} 个从臂校准文件")
            for f in calib_files:
                print(f"    - {f.stem}")
        else:
            print("⚠ 从臂校准目录存在但无校准文件")
            warnings.append("从臂未校准")
    else:
        print("⚠ 从臂校准目录不存在")
        warnings.append("从臂未校准")
    
    # 总结
    print("\n" + "=" * 70)
    if not issues and not warnings:
        print("✓ 环境配置完整，可以开始部署！")
    elif not issues:
        print("⚠ 环境基本配置完成，但有警告：")
        for w in warnings:
            print(f"  - {w}")
        print("\n可以尝试部署，但可能遇到问题。")
    else:
        print("✗ 环境配置有问题，需要修复：")
        for issue in issues:
            print(f"  - {issue}")
        print("\n请先修复这些问题再部署。")
    print("=" * 70)

if __name__ == "__main__":
    check_env()
