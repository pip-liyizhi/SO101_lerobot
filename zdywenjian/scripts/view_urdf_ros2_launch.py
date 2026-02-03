#!/usr/bin/env python3
"""
ROS2 Launch文件：用于可视化URDF文件（简化版）
"""

import os
import sys
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def launch_setup(context, *args, **kwargs):
    # 获取URDF文件路径
    urdf_file = LaunchConfiguration('urdf_file').perform(context)
    
    # 如果未提供，使用默认路径
    if not urdf_file:
        urdf_file = os.path.join(
            '/home/leaprobotics002/project',
            'lerobot_upstream_ws/HIL-SERL/assets/so101_new_calib.urdf'
        )
    
    # 检查文件是否存在
    if not os.path.exists(urdf_file):
        print(f"错误: URDF文件不存在: {urdf_file}")
        sys.exit(1)
    
    # 读取URDF文件内容
    with open(urdf_file, 'r') as f:
        robot_description = f.read()
    
    print(f"加载URDF文件: {urdf_file}")
    
    # Robot State Publisher节点
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description
        }]
    )
    
    # RViz2节点
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen'
    )
    
    return [robot_state_publisher_node, rviz_node]


def generate_launch_description():
    # 声明启动参数
    urdf_file_arg = DeclareLaunchArgument(
        'urdf_file',
        default_value='',
        description='URDF文件的完整路径'
    )
    
    return LaunchDescription([
        urdf_file_arg,
        OpaqueFunction(function=launch_setup)
    ])
