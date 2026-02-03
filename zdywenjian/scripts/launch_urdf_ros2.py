#!/usr/bin/env python3
"""
使用Python直接启动robot_state_publisher和rviz2
"""

import sys
import os
import subprocess
import signal
import time

def main():
    if len(sys.argv) < 2:
        urdf_file = '/home/leaprobotics002/project/lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf'
    else:
        urdf_file = sys.argv[1]
    
    if not os.path.exists(urdf_file):
        print(f"错误: URDF文件不存在: {urdf_file}")
        sys.exit(1)
    
    # 读取URDF内容
    with open(urdf_file, 'r') as f:
        robot_description = f.read()
    
    print("==========================================")
    print("启动ROS2 URDF可视化")
    print("==========================================")
    print(f"URDF文件: {urdf_file}")
    print("")
    
    # 设置ROS2环境
    os.environ['ROS_DOMAIN_ID'] = '0'
    
    # 启动robot_state_publisher
    print("步骤1: 启动robot_state_publisher...")
    
    # 使用rclpy直接启动
    try:
        import rclpy
        from rclpy.node import Node
        from robot_state_publisher import RobotStatePublisher
        
        rclpy.init()
        node = Node('robot_state_publisher_wrapper')
        node.declare_parameter('robot_description', robot_description)
        
        # 创建RobotStatePublisher
        robot_state_publisher = RobotStatePublisher(node)
        print("✓ robot_state_publisher已启动")
        
        # 在后台运行
        import threading
        def spin_node():
            rclpy.spin(node)
        
        spin_thread = threading.Thread(target=spin_node, daemon=True)
        spin_thread.start()
        
        time.sleep(2)
        
    except ImportError:
        print("无法使用rclpy，尝试使用subprocess...")
        # 备用方法：使用subprocess，通过文件传递
        import tempfile
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.urdf', delete=False) as f:
            f.write(robot_description)
            temp_urdf = f.name
        
        # 使用ros2 run，但通过文件路径传递
        # 这个方法需要robot_state_publisher支持从文件读取
        # 实际上，我们需要使用launch文件
        
        print("请使用以下方法：")
        print("1. 使用urdf-viz（最简单）：")
        print(f"   ./urdf-viz {urdf_file}")
        print("")
        print("2. 手动启动（两个终端）：")
        print("   终端1:")
        print(f"     ros2 run robot_state_publisher robot_state_publisher --ros-args -p robot_description_file:={temp_urdf}")
        print("   终端2:")
        print("     rviz2")
        
        os.unlink(temp_urdf)
        return
    
    print("")
    print("步骤2: 启动RViz2...")
    print("")
    print("RViz2设置步骤：")
    print("1. 在RViz2左侧面板的 'Global Options' 中：")
    print("   - 将 'Fixed Frame' 从 'map' 改为 'base_link'")
    print("")
    print("2. 添加RobotModel显示：")
    print("   - 点击 'Add' 按钮（或按 'a' 键）")
    print("   - 选择 'RobotModel'")
    print("   - 点击 'OK'")
    print("")
    
    # 启动rviz2
    try:
        subprocess.run(['rviz2'], check=True)
    except KeyboardInterrupt:
        print("\n正在退出...")
    finally:
        print("正在清理...")
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
