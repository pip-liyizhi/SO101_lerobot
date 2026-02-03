#!/usr/bin/env python3
"""
检查 Paligemma Tokenizer 是否已正确安装
"""

import os
from pathlib import Path

def check_tokenizer():
    """检查 tokenizer 是否存在"""
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    tokenizer_dir = cache_dir / "models--google--paligemma-3b-pt-224" / "snapshots" / "main"
    
    print("=" * 70)
    print("Paligemma Tokenizer 检查")
    print("=" * 70)
    
    # 检查目录是否存在
    if not tokenizer_dir.exists():
        print(f"✗ Tokenizer 目录不存在: {tokenizer_dir}")
        print("\n请按照 MANUAL_TOKENIZER_DOWNLOAD.md 中的说明手动下载 tokenizer")
        return False
    
    print(f"✓ 找到 tokenizer 目录: {tokenizer_dir}")
    
    # 检查必需文件
    required_files = [
        "tokenizer_config.json",
        "tokenizer.json",
    ]
    
    optional_files = [
        "vocab.txt",
        "merges.txt",
        "special_tokens_map.json",
        "added_tokens.json",
    ]
    
    missing_required = []
    missing_optional = []
    
    for file in required_files:
        file_path = tokenizer_dir / file
        if file_path.exists():
            print(f"  ✓ {file}")
        else:
            print(f"  ✗ {file} (缺失)")
            missing_required.append(file)
    
    for file in optional_files:
        file_path = tokenizer_dir / file
        if file_path.exists():
            print(f"  ✓ {file} (可选)")
        else:
            missing_optional.append(file)
    
    if missing_required:
        print(f"\n✗ 缺少必需文件: {', '.join(missing_required)}")
        return False
    
    # 尝试加载 tokenizer
    print("\n尝试加载 tokenizer...")
    try:
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(
            str(tokenizer_dir),
            local_files_only=True
        )
        print(f"✓ Tokenizer 加载成功！")
        print(f"  词汇表大小: {len(tokenizer)}")
        return True
    except Exception as e:
        print(f"✗ Tokenizer 加载失败: {e}")
        return False

if __name__ == "__main__":
    success = check_tokenizer()
    if success:
        print("\n" + "=" * 70)
        print("✓ Tokenizer 已就绪，可以运行 Pi0.5 推理！")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("✗ Tokenizer 未就绪，请先下载 tokenizer")
        print("=" * 70)
        exit(1)
