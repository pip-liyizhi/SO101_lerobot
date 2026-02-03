#!/usr/bin/env python3
"""
验证 tokenizer 是否正确安装
"""

import os
from pathlib import Path

def check_tokenizer():
    """检查 tokenizer 文件是否存在"""
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    model_dir = cache_dir / "models--google--paligemma-3b-pt-224" / "snapshots" / "main"
    
    print("=" * 70)
    print("检查 Tokenizer 文件")
    print("=" * 70)
    print(f"缓存目录: {cache_dir}")
    print(f"模型目录: {model_dir}")
    print()
    
    required_files = [
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "tokenizer.model"
    ]
    
    all_exist = True
    for file in required_files:
        file_path = model_dir / file
        exists = file_path.exists()
        size = file_path.stat().st_size if exists else 0
        status = "✓" if exists else "✗"
        print(f"{status} {file:30s} {'存在' if exists else '缺失'} ({size:,} bytes)")
        if not exists:
            all_exist = False
    
    print()
    
    # 检查符号链接
    latest_link = cache_dir / "models--google--paligemma-3b-pt-224" / "latest"
    if latest_link.exists() and latest_link.is_symlink():
        print(f"✓ 符号链接 'latest' 存在: {latest_link.readlink()}")
    else:
        print(f"✗ 符号链接 'latest' 不存在或无效")
        all_exist = False
    
    print()
    print("=" * 70)
    
    if all_exist:
        print("✓ 所有文件都存在，尝试加载 tokenizer...")
        try:
            from transformers import AutoTokenizer
            tokenizer = AutoTokenizer.from_pretrained(
                'google/paligemma-3b-pt-224',
                local_files_only=True
            )
            print("✓ Tokenizer 加载成功！")
            print(f"  词汇表大小: {len(tokenizer)}")
            return True
        except Exception as e:
            print(f"✗ Tokenizer 加载失败: {e}")
            return False
    else:
        print("✗ 部分文件缺失，请检查下载")
        return False

if __name__ == "__main__":
    success = check_tokenizer()
    exit(0 if success else 1)
