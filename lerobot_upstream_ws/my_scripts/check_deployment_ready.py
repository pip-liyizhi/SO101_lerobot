#!/usr/bin/env python3
"""
检查 Pi0.5 + SO101 部署环境是否就绪
"""

import sys
from pathlib import Path

def check_pytorch():
    """检查 PyTorch 和 GPU"""
    print("=" * 60)
    print("检查 PyTorch 和 GPU")
    print("=" * 60)
    try:
        import torch
        print(f"✓ PyTorch: {torch.__version__}")
        if torch.cuda.is_available():
            print(f"✓ CUDA 可用")
            print(f"  GPU: {torch.cuda.get_device_name(0)}")
            print(f"  显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
            try:
                archs = torch.cuda.get_arch_list()
                if 'sm_120' in archs:
                    print(f"  ✓ 支持 RTX 5080 (sm_120)")
                else:
                    print(f"  ⚠ 不支持 sm_120: {archs}")
            except:
                pass
            return True
        else:
            print("⚠ CUDA 不可用")
            return False
    except ImportError:
        print("✗ PyTorch 未安装")
        return False

def check_lerobot():
    """检查 LeRobot"""
    print("\n" + "=" * 60)
    print("检查 LeRobot")
    print("=" * 60)
    try:
        import lerobot
        print(f"✓ lerobot: {lerobot.__version__}")
        
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        print("✓ PI05Policy 可导入")
        
        from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
        print("✓ SO101Follower 可导入")
        
        return True
    except ImportError as e:
        print(f"✗ LeRobot 导入失败: {e}")
        return False

def check_model():
    """检查模型权重"""
    print("\n" + "=" * 60)
    print("检查模型权重")
    print("=" * 60)
    model_path = Path(__file__).parent.parent / "models" / "pi05_base"
    if model_path.exists():
        model_file = model_path / "model.safetensors"
        if model_file.exists():
            size_gb = model_file.stat().st_size / (1024**3)
            print(f"✓ 模型文件存在: {model_path}")
            print(f"  大小: {size_gb:.1f} GB")
            return True
        else:
            print(f"✗ 模型权重文件不存在: {model_file}")
            return False
    else:
        print(f"✗ 模型目录不存在: {model_path}")
        return False

def check_robot_port():
    """检查 SO101 端口"""
    print("\n" + "=" * 60)
    print("检查 SO101 端口")
    print("=" * 60)
    port = Path("/dev/ttyACM0")
    if port.exists():
        print(f"✓ 端口存在: {port}")
        # 检查权限
        import os
        if os.access(port, os.R_OK | os.W_OK):
            print("✓ 端口可读写")
        else:
            print("⚠ 端口权限可能不足（需要 dialout 组）")
        return True
    else:
        print(f"✗ 端口不存在: {port}")
        return False

def check_camera():
    """检查摄像头"""
    print("\n" + "=" * 60)
    print("检查摄像头")
    print("=" * 60)
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print(f"✓ 摄像头 0 可用")
                print(f"  分辨率: {frame.shape[1]}x{frame.shape[0]}")
                cap.release()
                return True
            else:
                print("⚠ 摄像头 0 打开但无法读取画面")
                cap.release()
                return False
        else:
            print("✗ 摄像头 0 不可用")
            return False
    except ImportError:
        print("✗ OpenCV 未安装")
        return False

def check_cli():
    """检查 CLI 工具"""
    print("\n" + "=" * 60)
    print("检查 CLI 工具")
    print("=" * 60)
    import shutil
    tools = ["lerobot-record", "lerobot-teleoperate", "lerobot-calibrate"]
    all_ok = True
    for tool in tools:
        if shutil.which(tool):
            print(f"✓ {tool} 可用")
        else:
            print(f"✗ {tool} 不可用")
            all_ok = False
    return all_ok

def main():
    print("\n" + "=" * 60)
    print("Pi0.5 + SO101 部署环境检查")
    print("=" * 60)
    
    results = {
        "PyTorch/GPU": check_pytorch(),
        "LeRobot": check_lerobot(),
        "模型权重": check_model(),
        "SO101 端口": check_robot_port(),
        "摄像头": check_camera(),
        "CLI 工具": check_cli(),
    }
    
    print("\n" + "=" * 60)
    print("检查结果汇总")
    print("=" * 60)
    all_ok = True
    for name, ok in results.items():
        status = "✓" if ok else "✗"
        print(f"{status} {name}")
        if not ok:
            all_ok = False
    
    print("\n" + "=" * 60)
    if all_ok:
        print("✓ 所有检查通过！环境已就绪，可以部署。")
        print("\n下一步：")
        print("1. 确认 SO101 已校准（如未校准，运行: lerobot-calibrate --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=YOUR_ID）")
        print("2. 运行部署脚本（需要你明确同意才会启动机械臂）")
        return 0
    else:
        print("⚠ 部分检查未通过，请修复后再继续。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
