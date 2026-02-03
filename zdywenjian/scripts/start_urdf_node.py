#!/usr/bin/env python3
"""
启动robot_state_publisher并加载URDF文件的Python脚本
"""

import sys
import os
import rclpy
from rclpy.node import Node
from robot_state_publisher import RobotStatePublisher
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
    
    print(f"加载URDF文件: {urdf_file}")
    
    # 初始化ROS2
    rclpy.init()
    
    # 创建节点
    node = Node('robot_state_publisher_wrapper')
    
    # 设置robot_description参数
    node.declare_parameter('robot_description', robot_description)
    
    # 创建RobotStatePublisher
    try:
        robot_state_publisher = RobotStatePublisher(node)
        print("✓ robot_state_publisher已启动")
        print("  按Ctrl+C退出")
        
        # 运行节点
        rclpy.spin(node)
    except KeyboardInterrupt:
        print("\n正在退出...")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
