#!/usr/bin/env python3
"""
下载或查找 SO-100 URDF 文件的辅助脚本
SO-101 使用 SO-100 的 URDF 文件（两者运动学结构相同）
"""

import os
import sys
from pathlib import Path

def find_urdf_in_lerobot():
    """在已安装的 LeRobot 包中查找 URDF 文件"""
    try:
        import lerobot
        lerobot_path = Path(lerobot.__file__).parent
        print(f"LeRobot 安装路径: {lerobot_path}")
        
        # 常见的 URDF 文件位置
        possible_paths = [
            lerobot_path / "common" / "robot_devices" / "robots" / "so100.urdf",
            lerobot_path / "common" / "assets" / "urdf" / "so100" / "so100.urdf",
            lerobot_path.parent / "lerobot" / "common" / "robot_devices" / "robots" / "so100.urdf",
        ]
        
        for path in possible_paths:
            if path.exists():
                print(f"✓ 找到 URDF 文件: {path}")
                return str(path.resolve())
        
        print("✗ 在 LeRobot 安装目录中未找到 URDF 文件")
        return None
    except ImportError:
        print("✗ 无法导入 lerobot，请确保已安装 LeRobot")
        return None

def find_urdf_in_project():
    """在项目目录中查找 URDF 文件"""
    project_root = Path(__file__).parent.parent.parent
    print(f"项目根目录: {project_root}")
    
    # 使用 find 命令查找
    import subprocess
    try:
        result = subprocess.run(
            ["find", str(project_root), "-name", "so100.urdf", "-type", "f"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            urdf_path = result.stdout.strip().split('\n')[0]
            print(f"✓ 在项目目录中找到 URDF 文件: {urdf_path}")
            return urdf_path
    except Exception as e:
        print(f"查找过程中出错: {e}")
    
    print("✗ 在项目目录中未找到 URDF 文件")
    return None

def download_from_github():
    """从 GitHub 下载 URDF 文件（需要网络连接）"""
    import urllib.request
    import tempfile
    
    # LeRobot GitHub 仓库的常见 URDF 路径
    urls = [
        "https://raw.githubusercontent.com/huggingface/lerobot/main/lerobot/common/robot_devices/robots/so100.urdf",
        "https://raw.githubusercontent.com/huggingface/lerobot/main/common/robot_devices/robots/so100.urdf",
    ]
    
    target_dir = Path(__file__).parent.parent / "assets"
    target_dir.mkdir(exist_ok=True)
    target_path = target_dir / "so100.urdf"
    
    print(f"尝试从 GitHub 下载 URDF 文件到: {target_path}")
    
    for url in urls:
        try:
            print(f"尝试 URL: {url}")
            urllib.request.urlretrieve(url, target_path)
            if target_path.exists() and target_path.stat().st_size > 0:
                print(f"✓ 成功下载 URDF 文件到: {target_path}")
                return str(target_path.resolve())
        except Exception as e:
            print(f"✗ 下载失败: {e}")
            continue
    
    return None

def main():
    print("=" * 60)
    print("SO-100 URDF 文件查找/下载工具")
    print("=" * 60)
    print()
    
    # 1. 在已安装的 LeRobot 中查找
    print("步骤 1: 在已安装的 LeRobot 包中查找...")
    urdf_path = find_urdf_in_lerobot()
    if urdf_path:
        print(f"\n✓ 找到 URDF 文件: {urdf_path}")
        print(f"\n请在 train_config_hilserl.json 中设置:")
        print(f'  "urdf_path": "{urdf_path}"')
        return 0
    
    print()
    
    # 2. 在项目目录中查找
    print("步骤 2: 在项目目录中查找...")
    urdf_path = find_urdf_in_project()
    if urdf_path:
        print(f"\n✓ 找到 URDF 文件: {urdf_path}")
        print(f"\n请在 train_config_hilserl.json 中设置:")
        print(f'  "urdf_path": "{urdf_path}"')
        return 0
    
    print()
    
    # 3. 尝试从 GitHub 下载
    print("步骤 3: 尝试从 GitHub 下载...")
    print("（需要网络连接）")
    urdf_path = download_from_github()
    if urdf_path:
        print(f"\n✓ 成功下载 URDF 文件: {urdf_path}")
        print(f"\n请在 train_config_hilserl.json 中设置:")
        print(f'  "urdf_path": "{urdf_path}"')
        return 0
    
    print()
    print("=" * 60)
    print("未找到或无法下载 URDF 文件")
    print("=" * 60)
    print()
    print("请手动获取 URDF 文件:")
    print("1. 从 LeRobot GitHub 仓库下载:")
    print("   https://github.com/huggingface/lerobot")
    print("   查找文件: lerobot/common/robot_devices/robots/so100.urdf")
    print()
    print("2. 或从 SO-100 官方资源获取")
    print()
    print("3. 将文件放置在项目目录，例如:")
    print("   lerobot_upstream_ws/HIL-serl2/assets/so100.urdf")
    print()
    print("4. 在 train_config_hilserl.json 中设置路径:")
    print('   "urdf_path": "lerobot_upstream_ws/HIL-serl2/assets/so100.urdf"')
    print()
    print("详细说明请查看: lerobot_upstream_ws/HIL-serl2/URDF配置说明.md")
    
    return 1

if __name__ == "__main__":
    sys.exit(main())
