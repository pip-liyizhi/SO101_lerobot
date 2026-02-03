#!/usr/bin/env python3
"""
SO101 平台诊断和纠正脚本
检查 SO101 arm 平台的配置是否正确
"""

import sys
import subprocess
from pathlib import Path

def check_ports():
    """检查串口设备"""
    print("=" * 60)
    print("检查串口设备")
    print("=" * 60)
    
    import glob
    ports = glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")
    
    if ports:
        print(f"\n✓ 找到 {len(ports)} 个串口设备:")
        for port in sorted(ports):
            print(f"  - {port}")
        return ports
    else:
        print("\n✗ 未找到串口设备")
        print("  请检查:")
        print("  1. USB 线是否连接")
        print("  2. 驱动是否安装 (CH340/CH341)")
        print("  3. 设备权限是否正确")
        return []

def check_motors_bus():
    """检查电机总线"""
    print("\n" + "=" * 60)
    print("检查电机总线")
    print("=" * 60)
    
    try:
        from lerobot.scripts.lerobot_find_motors_bus_port import find_motors_bus_port
        
        print("\n正在扫描电机总线...")
        # 这里需要实际的端口扫描逻辑
        print("  提示: 运行以下命令查找电机总线:")
        print("    lerobot-find-motors-bus-port")
        print("  或")
        print("    python -m lerobot.scripts.lerobot_find_motors_bus_port")
        
    except Exception as e:
        print(f"  无法自动检测: {e}")
        print("  请手动运行: lerobot-find-motors-bus-port")

def check_so101_modules():
    """检查 SO101 模块"""
    print("\n" + "=" * 60)
    print("检查 SO101 模块")
    print("=" * 60)
    
    try:
        from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
        print("✓ SO101 Follower 模块可用")
    except ImportError as e:
        print(f"✗ SO101 Follower 模块不可用: {e}")
        return False
    
    try:
        from lerobot.teleoperators.so101_leader import SO101Leader, SO101LeaderConfig
        print("✓ SO101 Leader 模块可用")
    except ImportError as e:
        print(f"✗ SO101 Leader 模块不可用: {e}")
        return False
    
    return True

def check_calibration():
    """检查校准状态"""
    print("\n" + "=" * 60)
    print("检查校准状态")
    print("=" * 60)
    
    calibration_dir = Path.home() / ".lerobot" / "calibrations"
    
    if calibration_dir.exists():
        calibrations = list(calibration_dir.glob("*so101*"))
        if calibrations:
            print(f"\n✓ 找到 {len(calibrations)} 个校准文件:")
            for cal in calibrations:
                print(f"  - {cal.name}")
        else:
            print("\n⚠ 未找到 SO101 校准文件")
            print("  需要运行校准:")
            print("    lerobot-calibrate --robot.type=so101_follower")
            print("    lerobot-calibrate --teleop.type=so101_leader")
    else:
        print("\n⚠ 校准目录不存在")
        print("  需要运行校准命令")

def check_cameras():
    """检查摄像头"""
    print("\n" + "=" * 60)
    print("检查摄像头")
    print("=" * 60)
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            print("✓ 摄像头 0 可用")
            ret, frame = cap.read()
            if ret:
                print(f"  分辨率: {frame.shape[1]}x{frame.shape[0]}")
            cap.release()
        else:
            print("✗ 摄像头 0 不可用")
    except ImportError:
        print("⚠ OpenCV 未安装，无法检查摄像头")
    except Exception as e:
        print(f"⚠ 摄像头检查失败: {e}")

def generate_config_template():
    """生成配置模板"""
    print("\n" + "=" * 60)
    print("生成 SO101 配置模板")
    print("=" * 60)
    
    config = """# SO101 平台配置模板
# 根据你的实际硬件修改以下参数

# Follower 机器人配置
follower:
  type: "so101_follower"
  port: "/dev/ttyUSB0"  # 修改为你的实际端口
  id: "my_so101_follower"  # 唯一标识符
  baudrate: 1000000  # 波特率
  
  # 电机配置（6个关节）
  motors:
    - id: 1  # shoulder_pan
    - id: 2  # shoulder_lift
    - id: 3  # elbow
    - id: 4  # wrist_1
    - id: 5  # wrist_2
    - id: 6  # gripper
  
  # 摄像头配置（可选）
  cameras:
    front:
      type: "opencv"
      index_or_path: 0
      width: 640
      height: 480
      fps: 30

# Leader 遥操作设备配置
leader:
  type: "so101_leader"
  port: "/dev/ttyUSB1"  # 修改为你的实际端口
  id: "my_so101_leader"  # 唯一标识符
  baudrate: 1000000  # 波特率

# 使用说明:
# 1. 修改端口号（使用 lerobot-find-motors-bus-port 查找）
# 2. 运行校准: lerobot-calibrate --robot.type=so101_follower --robot.port=YOUR_PORT
# 3. 测试遥操作: lerobot-teleoperate --robot.type=so101_follower --teleop.type=so101_leader
"""
    
    config_file = Path("so101_config.yaml")
    config_file.write_text(config)
    print(f"\n✓ 配置模板已保存到: {config_file}")
    print("  请根据你的硬件修改配置")

def main():
    print("\n" + "=" * 60)
    print("SO101 平台诊断")
    print("=" * 60)
    
    # 检查模块
    if not check_so101_modules():
        print("\n✗ SO101 模块检查失败")
        return 1
    
    # 检查串口
    ports = check_ports()
    
    # 检查电机总线
    check_motors_bus()
    
    # 检查校准
    check_calibration()
    
    # 检查摄像头
    check_cameras()
    
    # 生成配置模板
    generate_config_template()
    
    # 总结
    print("\n" + "=" * 60)
    print("诊断完成")
    print("=" * 60)
    print("\n下一步操作:")
    print("1. 确认串口端口号")
    print("2. 运行校准命令")
    print("3. 测试遥操作")
    print("4. 开始录制数据或部署模型")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
