#!/usr/bin/env python3
"""
ROS2 Launch文件：用于可视化URDF文件
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import os


def launch_setup(context, *args, **kwargs):
    # 获取URDF文件路径
    urdf_file = LaunchConfiguration('urdf_file').perform(context)
    if not urdf_file:
        urdf_file = os.path.join(
            '/home/leaprobotics002/project',
            'lerobot_upstream_ws/HIL-SERL/assets/so100.urdf'
        )
    
    # 读取URDF文件内容
    if not os.path.exists(urdf_file):
        raise FileNotFoundError(f"URDF文件不存在: {urdf_file}")
    
    with open(urdf_file, 'r') as f:
        robot_description = f.read()
    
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
        description='URDF文件的完整路径（可选，默认使用so100.urdf）'
    )
    
    return LaunchDescription([
        urdf_file_arg,
        OpaqueFunction(function=launch_setup)
    ])
