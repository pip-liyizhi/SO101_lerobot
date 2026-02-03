#!/usr/bin/env python3
"""
Pi 0.5 模型下载脚本
用于手动下载或验证模型文件
"""

import os
from pathlib import Path

def get_model_info():
    """获取模型信息"""
    print("=" * 60)
    print("Pi 0.5 模型下载信息")
    print("=" * 60)
    
    model_id = "lerobot/pi05_base"
    base_url = "https://huggingface.co/lerobot/pi05_base"
    
    print(f"\n模型 ID: {model_id}")
    print(f"模型页面: {base_url}")
    print(f"文件列表: {base_url}/tree/main")
    
    # 预期的文件列表
    expected_files = [
        "config.json",
        "model.safetensors",  # 或 pytorch_model.bin
        "preprocessor_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "vocab.json",
        "merges.txt",
        "README.md",
    ]
    
    print("\n预期文件列表:")
    for i, file in enumerate(expected_files, 1):
        print(f"  {i}. {file}")
        print(f"     下载链接: {base_url}/resolve/main/{file}")
    
    print("\n" + "=" * 60)
    print("下载方法")
    print("=" * 60)
    
    print("\n方法 1: 使用 huggingface-cli（推荐）")
    print("  huggingface-cli download lerobot/pi05_base")
    
    print("\n方法 2: 从网页下载")
    print(f"  访问: {base_url}/tree/main")
    print("  点击每个文件右侧的下载按钮")
    
    print("\n方法 3: 使用 Python")
    print("  from huggingface_hub import snapshot_download")
    print("  snapshot_download(repo_id='lerobot/pi05_base')")
    
    # 缓存目录
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    model_cache = cache_dir / "models--lerobot--pi05_base"
    
    print("\n" + "=" * 60)
    print("放置位置")
    print("=" * 60)
    print(f"\n下载后放置到:")
    print(f"  {model_cache}/snapshots/[commit_hash]/")
    print(f"\n或让脚本自动处理，放置到:")
    print(f"  {cache_dir}/")

def check_local_model():
    """检查本地是否有模型"""
    print("\n" + "=" * 60)
    print("检查本地模型")
    print("=" * 60)
    
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    model_cache = cache_dir / "models--lerobot--pi05_base"
    
    if model_cache.exists():
        print(f"\n✓ 找到模型缓存目录: {model_cache}")
        
        # 查找 snapshots
        snapshots = list(model_cache.glob("snapshots/*"))
        if snapshots:
            snapshot_dir = snapshots[0]
            print(f"✓ 找到快照目录: {snapshot_dir}")
            
            # 检查关键文件
            key_files = ["config.json", "model.safetensors", "pytorch_model.bin"]
            print("\n检查关键文件:")
            for key_file in key_files:
                file_path = snapshot_dir / key_file
                if file_path.exists():
                    size = file_path.stat().st_size / (1024 ** 2)  # MB
                    print(f"  ✓ {key_file}: {size:.2f} MB")
                else:
                    print(f"  ✗ {key_file}: 未找到")
        else:
            print("✗ 未找到快照目录")
    else:
        print(f"\n✗ 模型缓存目录不存在: {model_cache}")
        print("  需要下载模型")

if __name__ == "__main__":
    get_model_info()
    check_local_model()
    
    print("\n" + "=" * 60)
    print("完成")
    print("=" * 60)
    print("\n下载完成后，运行:")
    print("  python scripts/test_pi05_inference.py")
