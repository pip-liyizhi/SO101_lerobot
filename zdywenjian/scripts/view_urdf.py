#!/usr/bin/env python3
"""
简单的URDF查看器
支持解析和显示URDF文件的基本信息
如果安装了matplotlib，可以显示3D可视化
"""

import xml.etree.ElementTree as ET
import sys
import os
import argparse
from typing import Dict, List, Tuple, Optional

try:
    import numpy as np
    import matplotlib
    # 使用非交互式后端（适合无图形界面环境）
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("警告: matplotlib未安装，将只显示文本信息。")
    print("要安装: pip install matplotlib numpy")


class URDFViewer:
    def __init__(self, urdf_file: str):
        self.urdf_file = urdf_file
        self.tree = ET.parse(urdf_file)
        self.root = self.tree.getroot()
        self.robot_name = self.root.get('name', 'unknown')
        self.links = {}
        self.joints = {}
        self.parse_urdf()
    
    def parse_urdf(self):
        """解析URDF文件"""
        # 解析所有link
        for link in self.root.findall('link'):
            link_name = link.get('name')
            self.links[link_name] = {
                'visual': [],
                'collision': [],
                'inertial': None
            }
            
            # 解析visual元素
            for visual in link.findall('visual'):
                geometry = visual.find('geometry')
                origin = visual.find('origin')
                material = visual.find('material')
                
                visual_data = {
                    'geometry': self.parse_geometry(geometry),
                    'origin': self.parse_origin(origin),
                    'material': self.parse_material(material)
                }
                self.links[link_name]['visual'].append(visual_data)
        
        # 解析所有joint
        for joint in self.root.findall('joint'):
            joint_name = joint.get('name')
            joint_type = joint.get('type')
            parent = joint.find('parent')
            child = joint.find('child')
            origin = joint.find('origin')
            axis = joint.find('axis')
            limit = joint.find('limit')
            
            self.joints[joint_name] = {
                'type': joint_type,
                'parent': parent.get('link') if parent is not None else None,
                'child': child.get('link') if child is not None else None,
                'origin': self.parse_origin(origin),
                'axis': self.parse_axis(axis),
                'limit': self.parse_limit(limit)
            }
    
    def parse_geometry(self, geometry):
        """解析几何形状"""
        if geometry is None:
            return None
        
        for shape in ['box', 'cylinder', 'sphere', 'mesh']:
            elem = geometry.find(shape)
            if elem is not None:
                if shape == 'box':
                    return {'type': 'box', 'size': elem.get('size', '').split()}
                elif shape == 'cylinder':
                    return {'type': 'cylinder', 'radius': elem.get('radius'), 'length': elem.get('length')}
                elif shape == 'sphere':
                    return {'type': 'sphere', 'radius': elem.get('radius')}
                elif shape == 'mesh':
                    return {'type': 'mesh', 'filename': elem.get('filename'), 'scale': elem.get('scale', '1 1 1')}
        return None
    
    def parse_origin(self, origin):
        """解析origin元素"""
        if origin is None:
            return {'xyz': [0, 0, 0], 'rpy': [0, 0, 0]}
        
        xyz_str = origin.get('xyz', '0 0 0')
        rpy_str = origin.get('rpy', '0 0 0')
        
        return {
            'xyz': [float(x) for x in xyz_str.split()],
            'rpy': [float(x) for x in rpy_str.split()]
        }
    
    def parse_material(self, material):
        """解析material元素"""
        if material is None:
            return None
        
        color = material.find('color')
        if color is not None:
            rgba_str = color.get('rgba', '0.5 0.5 0.5 1')
            return {'rgba': [float(x) for x in rgba_str.split()]}
        return None
    
    def parse_axis(self, axis):
        """解析axis元素"""
        if axis is None:
            return [0, 0, 1]
        xyz_str = axis.get('xyz', '0 0 1')
        return [float(x) for x in xyz_str.split()]
    
    def parse_limit(self, limit):
        """解析limit元素"""
        if limit is None:
            return None
        return {
            'lower': limit.get('lower'),
            'upper': limit.get('upper'),
            'effort': limit.get('effort'),
            'velocity': limit.get('velocity')
        }
    
    def print_info(self):
        """打印URDF信息"""
        print(f"\n机器人名称: {self.robot_name}")
        print(f"URDF文件: {self.urdf_file}")
        print(f"\n链接数量: {len(self.links)}")
        print(f"关节数量: {len(self.joints)}")
        
        print("\n=== 链接列表 ===")
        for link_name, link_data in self.links.items():
            print(f"\n链接: {link_name}")
            if link_data['visual']:
                print(f"  视觉元素数量: {len(link_data['visual'])}")
                for i, visual in enumerate(link_data['visual']):
                    if visual['geometry']:
                        geom = visual['geometry']
                        print(f"    视觉{i+1}: {geom['type']}")
                        if visual['origin']:
                            print(f"      位置: {visual['origin']['xyz']}")
        
        print("\n=== 关节列表 ===")
        for joint_name, joint_data in self.joints.items():
            print(f"\n关节: {joint_name}")
            print(f"  类型: {joint_data['type']}")
            print(f"  父链接: {joint_data['parent']}")
            print(f"  子链接: {joint_data['child']}")
            if joint_data['origin']:
                print(f"  位置: {joint_data['origin']['xyz']}")
            if joint_data['limit']:
                limit = joint_data['limit']
                print(f"  限制: lower={limit.get('lower')}, upper={limit.get('upper')}")
    
    def rpy_to_rotation_matrix(self, rpy):
        """将RPY（roll-pitch-yaw）转换为旋转矩阵"""
        roll, pitch, yaw = rpy
        # 绕X轴旋转（roll）
        Rx = np.array([[1, 0, 0],
                       [0, np.cos(roll), -np.sin(roll)],
                       [0, np.sin(roll), np.cos(roll)]])
        # 绕Y轴旋转（pitch）
        Ry = np.array([[np.cos(pitch), 0, np.sin(pitch)],
                       [0, 1, 0],
                       [-np.sin(pitch), 0, np.cos(pitch)]])
        # 绕Z轴旋转（yaw）
        Rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                       [np.sin(yaw), np.cos(yaw), 0],
                       [0, 0, 1]])
        # 组合旋转：R = Rz * Ry * Rx
        return Rz @ Ry @ Rx
    
    def create_transform_matrix(self, xyz, rpy):
        """创建4x4齐次变换矩阵"""
        T = np.eye(4)
        T[:3, 3] = xyz
        T[:3, :3] = self.rpy_to_rotation_matrix(rpy)
        return T
    
    def visualize(self):
        """可视化URDF（如果matplotlib可用）"""
        if not HAS_MATPLOTLIB:
            print("\n无法可视化: 请安装matplotlib和numpy")
            print("安装命令: pip install matplotlib numpy")
            return
        
        fig = plt.figure(figsize=(16, 12))
        ax = fig.add_subplot(111, projection='3d')
        
        # 存储每个链接的变换矩阵
        link_transforms = {}
        link_transforms['base_link'] = np.eye(4)
        
        # 递归计算每个链接的变换矩阵
        def calculate_transforms(link_name, parent_transform):
            for joint_name, joint_data in self.joints.items():
                if joint_data['parent'] == link_name:
                    child_name = joint_data['child']
                    if child_name in link_transforms:
                        continue  # 已经计算过
                    
                    origin = joint_data['origin']
                    xyz = np.array(origin['xyz']) if origin else np.array([0, 0, 0])
                    rpy = np.array(origin['rpy']) if origin else np.array([0, 0, 0])
                    
                    # 计算关节的变换矩阵
                    joint_transform = self.create_transform_matrix(xyz, rpy)
                    # 累积变换
                    child_transform = parent_transform @ joint_transform
                    link_transforms[child_name] = child_transform
                    
                    # 递归计算子链接
                    calculate_transforms(child_name, child_transform)
        
        # 从base_link开始计算
        calculate_transforms('base_link', link_transforms['base_link'])
        
        # 绘制链接
        colors = plt.cm.tab20(np.linspace(0, 1, len(self.links)))
        color_map = {name: colors[i] for i, name in enumerate(self.links.keys())}
        
        for link_name, link_data in self.links.items():
            link_transform = link_transforms.get(link_name, np.eye(4))
            
            for visual in link_data['visual']:
                if visual['geometry']:
                    geom = visual['geometry']
                    color = color_map.get(link_name, [0.5, 0.5, 0.5, 1])
                    if visual['material'] and 'rgba' in visual['material']:
                        color = visual['material']['rgba']
                    
                    # 获取视觉元素的变换
                    visual_origin = visual['origin']
                    visual_xyz = np.array(visual_origin['xyz']) if visual_origin else np.array([0, 0, 0])
                    visual_rpy = np.array(visual_origin['rpy']) if visual_origin else np.array([0, 0, 0])
                    visual_transform = link_transform @ self.create_transform_matrix(visual_xyz, visual_rpy)
                    
                    # 绘制几何体
                    self.draw_geometry_with_transform(ax, geom, visual_transform, color)
        
        # 绘制关节连接线（从父链接到子链接）
        for joint_name, joint_data in self.joints.items():
            parent = joint_data['parent']
            child = joint_data['child']
            if parent and child:
                parent_transform = link_transforms.get(parent, np.eye(4))
                child_transform = link_transforms.get(child, np.eye(4))
                parent_pos = parent_transform[:3, 3]
                child_pos = child_transform[:3, 3]
                ax.plot([parent_pos[0], child_pos[0]], 
                        [parent_pos[1], child_pos[1]], 
                        [parent_pos[2], child_pos[2]], 
                        'k--', alpha=0.5, linewidth=2)
        
        # 设置坐标轴
        ax.set_xlabel('X (m)', fontsize=12)
        ax.set_ylabel('Y (m)', fontsize=12)
        ax.set_zlabel('Z (m)', fontsize=12)
        ax.set_title(f'URDF Visualization: {self.robot_name}', fontsize=14, fontweight='bold')
        
        # 设置相等的坐标轴比例
        all_positions = []
        for transform in link_transforms.values():
            all_positions.append(transform[:3, 3])
        if all_positions:
            all_positions = np.array(all_positions)
            max_range = np.array([all_positions[:, 0].max() - all_positions[:, 0].min(),
                                  all_positions[:, 1].max() - all_positions[:, 1].min(),
                                  all_positions[:, 2].max() - all_positions[:, 2].min()]).max() / 2.0
            mid_x = (all_positions[:, 0].max() + all_positions[:, 0].min()) * 0.5
            mid_y = (all_positions[:, 1].max() + all_positions[:, 1].min()) * 0.5
            mid_z = (all_positions[:, 2].max() + all_positions[:, 2].min()) * 0.5
            ax.set_xlim(mid_x - max_range, mid_x + max_range)
            ax.set_ylim(mid_y - max_range, mid_y + max_range)
            ax.set_zlim(mid_z - max_range, mid_z + max_range)
        
        ax.set_box_aspect([1,1,1])
        
        plt.tight_layout()
        
        # 保存图片（使用非交互式后端，直接保存）
        import os
        output_file = os.path.join(os.getcwd(), f"{self.robot_name}_urdf_view.png")
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"\n✓ 已保存可视化图片到: {output_file}")
        
        # 如果有图形界面，也尝试显示
        has_display = os.environ.get('DISPLAY') is not None
        if has_display:
            try:
                # 临时切换到交互式后端
                import matplotlib
                matplotlib.use('TkAgg')
                plt.show()
            except:
                pass
    
    def draw_geometry_with_transform(self, ax, geom, transform, color):
        """使用变换矩阵绘制几何形状"""
        if geom['type'] == 'box':
            size = [float(x) for x in geom['size']]
            self.draw_box_with_transform(ax, transform, size, color)
        elif geom['type'] == 'cylinder':
            radius = float(geom['radius'])
            length = float(geom['length'])
            self.draw_cylinder_with_transform(ax, transform, radius, length, color)
        elif geom['type'] == 'sphere':
            radius = float(geom['radius'])
            self.draw_sphere_with_transform(ax, transform, radius, color)
    
    def draw_box_with_transform(self, ax, transform, size, color):
        """使用变换矩阵绘制盒子"""
        dx, dy, dz = [s/2 for s in size]
        
        # 定义局部坐标系中的8个角点
        local_corners = np.array([
            [-dx, -dy, -dz], [dx, -dy, -dz],
            [dx, dy, -dz], [-dx, dy, -dz],
            [-dx, -dy, dz], [dx, -dy, dz],
            [dx, dy, dz], [-dx, dy, dz]
        ])
        
        # 应用变换矩阵
        corners_4d = np.hstack([local_corners, np.ones((8, 1))])
        world_corners = (transform @ corners_4d.T).T[:, :3]
        
        # 绘制边
        edges = [
            [0,1], [1,2], [2,3], [3,0],  # 底面
            [4,5], [5,6], [6,7], [7,4],  # 顶面
            [0,4], [1,5], [2,6], [3,7]   # 垂直边
        ]
        
        for edge in edges:
            p1, p2 = world_corners[edge[0]], world_corners[edge[1]]
            ax.plot([p1[0], p2[0]], [p1[1], p2[1]], [p1[2], p2[2]], 
                   color=color[:3], alpha=0.8, linewidth=2.5)
    
    def draw_cylinder_with_transform(self, ax, transform, radius, length, color):
        """使用变换矩阵绘制圆柱体"""
        # 生成圆柱体的点（在局部坐标系中，沿Z轴）
        n_points = 32
        theta = np.linspace(0, 2*np.pi, n_points)
        
        # 底部圆的点
        bottom_circle_local = np.array([
            [radius * np.cos(t), radius * np.sin(t), -length/2] 
            for t in theta
        ])
        
        # 顶部圆的点
        top_circle_local = np.array([
            [radius * np.cos(t), radius * np.sin(t), length/2] 
            for t in theta
        ])
        
        # 应用变换
        bottom_4d = np.hstack([bottom_circle_local, np.ones((n_points, 1))])
        top_4d = np.hstack([top_circle_local, np.ones((n_points, 1))])
        bottom_world = (transform @ bottom_4d.T).T[:, :3]
        top_world = (transform @ top_4d.T).T[:, :3]
        
        # 绘制底部圆
        for i in range(n_points-1):
            ax.plot([bottom_world[i, 0], bottom_world[i+1, 0]], 
                   [bottom_world[i, 1], bottom_world[i+1, 1]], 
                   [bottom_world[i, 2], bottom_world[i+1, 2]], 
                   color=color[:3], alpha=0.8, linewidth=2.5)
        
        # 绘制顶部圆
        for i in range(n_points-1):
            ax.plot([top_world[i, 0], top_world[i+1, 0]], 
                   [top_world[i, 1], top_world[i+1, 1]], 
                   [top_world[i, 2], top_world[i+1, 2]], 
                   color=color[:3], alpha=0.8, linewidth=2.5)
        
        # 绘制垂直边（每隔几个点画一条）
        for i in range(0, n_points, 4):
            ax.plot([bottom_world[i, 0], top_world[i, 0]], 
                   [bottom_world[i, 1], top_world[i, 1]], 
                   [bottom_world[i, 2], top_world[i, 2]], 
                   color=color[:3], alpha=0.8, linewidth=2)
    
    def draw_sphere_with_transform(self, ax, transform, radius, color):
        """使用变换矩阵绘制球体"""
        center = transform[:3, 3]
        u = np.linspace(0, 2 * np.pi, 20)
        v = np.linspace(0, np.pi, 20)
        x = center[0] + radius * np.outer(np.cos(u), np.sin(v))
        y = center[1] + radius * np.outer(np.sin(u), np.sin(v))
        z = center[2] + radius * np.outer(np.ones(np.size(u)), np.cos(v))
        ax.plot_surface(x, y, z, color=color[:3], alpha=0.8)


def main():
    parser = argparse.ArgumentParser(description='URDF文件查看器')
    parser.add_argument('urdf_file', help='URDF文件路径')
    parser.add_argument('--visualize', '-v', action='store_true', 
                       help='显示3D可视化（需要matplotlib）')
    parser.add_argument('--info', '-i', action='store_true', 
                       help='显示文本信息（默认）')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.urdf_file):
        print(f"错误: 文件不存在: {args.urdf_file}")
        sys.exit(1)
    
    try:
        viewer = URDFViewer(args.urdf_file)
        
        if args.visualize:
            viewer.visualize()
        else:
            viewer.print_info()
            if HAS_MATPLOTLIB:
                print("\n提示: 使用 --visualize 或 -v 参数可以显示3D可视化")
    
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
