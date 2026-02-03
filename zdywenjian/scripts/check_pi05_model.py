#!/usr/bin/env python3
"""
检查 Pi 0.5 模型下载和完整性
"""

import os
import sys
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download
import torch

def check_model_download():
    """检查模型是否已下载"""
    print("=" * 60)
    print("检查 Pi 0.5 模型下载状态")
    print("=" * 60)
    
    model_id = "lerobot/pi05_base"
    
    # 检查缓存目录
    cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
    model_cache = cache_dir / f"models--lerobot--pi05_base"
    
    print(f"\n模型 ID: {model_id}")
    print(f"缓存目录: {cache_dir}")
    print(f"模型缓存: {model_cache}")
    
    if model_cache.exists():
        print(f"\n✓ 找到模型缓存目录")
        
        # 列出文件
        files = list(model_cache.rglob("*"))
        print(f"  缓存文件数量: {len(files)}")
        
        # 检查关键文件
        key_files = [
            "config.json",
            "pytorch_model.bin",
            "model.safetensors",
            "tokenizer.json",
            "preprocessor_config.json"
        ]
        
        print("\n检查关键文件:")
        for key_file in key_files:
            found = list(model_cache.rglob(key_file))
            if found:
                size = found[0].stat().st_size / (1024 * 1024)  # MB
                print(f"  ✓ {key_file}: {size:.2f} MB")
            else:
                print(f"  ✗ {key_file}: 未找到")
        
        # 计算总大小
        total_size = sum(f.stat().st_size for f in model_cache.rglob("*") if f.is_file())
        total_size_gb = total_size / (1024 ** 3)
        print(f"\n  总缓存大小: {total_size_gb:.2f} GB")
        
        return True, model_cache
    else:
        print(f"\n✗ 模型缓存目录不存在")
        print("  模型尚未下载")
        return False, None

def check_model_access():
    """检查是否可以访问模型"""
    print("\n" + "=" * 60)
    print("检查模型访问权限")
    print("=" * 60)
    
    try:
        from huggingface_hub import HfApi
        api = HfApi()
        
        model_id = "lerobot/pi05_base"
        print(f"\n检查模型: {model_id}")
        
        try:
            model_info = api.model_info(model_id)
            print(f"✓ 可以访问模型")
            print(f"  模型 ID: {model_info.id}")
            print(f"  最后更新: {model_info.last_modified}")
            
            # 列出文件
            files = api.list_repo_files(model_id)
            print(f"\n  模型文件数量: {len(files)}")
            print(f"  主要文件:")
            for file in files[:10]:
                print(f"    - {file}")
            
            return True
        except Exception as e:
            print(f"✗ 无法访问模型: {e}")
            print("  请检查 Hugging Face Hub 登录状态")
            return False
    except ImportError:
        print("✗ huggingface_hub 未安装")
        return False

def check_model_loading():
    """检查模型是否可以加载"""
    print("\n" + "=" * 60)
    print("检查模型加载")
    print("=" * 60)
    
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        import torch
        
        model_id = "lerobot/pi05_base"
        device = "cuda" if torch.cuda.is_available() else "cpu"
        
        print(f"\n尝试加载模型: {model_id}")
        print(f"设备: {device}")
        print("（首次加载需要下载模型，可能需要几分钟）...")
        
        try:
            policy = PI05Policy.from_pretrained(model_id)
            print("✓ 模型加载成功")
            
            # 检查模型参数
            total_params = sum(p.numel() for p in policy.parameters())
            trainable_params = sum(p.numel() for p in policy.parameters() if p.requires_grad)
            
            print(f"\n模型信息:")
            print(f"  总参数数量: {total_params / 1e9:.2f}B")
            print(f"  可训练参数: {trainable_params / 1e9:.2f}B")
            
            # 移动到设备
            policy = policy.to(device)
            policy.eval()
            print(f"✓ 模型已移动到 {device}")
            
            return True, policy
        except Exception as e:
            print(f"✗ 模型加载失败: {e}")
            import traceback
            traceback.print_exc()
            return False, None
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        return False, None

def check_gpu_status():
    """检查 GPU 状态"""
    print("\n" + "=" * 60)
    print("检查 GPU 状态")
    print("=" * 60)
    
    try:
        import torch
        
        if torch.cuda.is_available():
            print(f"✓ CUDA 可用")
            print(f"  GPU 数量: {torch.cuda.device_count()}")
            
            for i in range(torch.cuda.device_count()):
                props = torch.cuda.get_device_properties(i)
                print(f"\n  GPU {i}: {props.name}")
                print(f"    总显存: {props.total_memory / 1024**3:.2f} GB")
                print(f"    计算能力: {props.major}.{props.minor}")
            
            # 检查当前显存使用
            if torch.cuda.device_count() > 0:
                torch.cuda.reset_peak_memory_stats()
                print(f"\n  当前显存使用: {torch.cuda.memory_allocated() / 1024**3:.2f} GB")
                print(f"  缓存显存: {torch.cuda.memory_reserved() / 1024**3:.2f} GB")
            
            return True
        else:
            print("⚠ CUDA 不可用，将使用 CPU")
            return False
    except ImportError:
        print("⚠ PyTorch 未安装，无法检查 GPU")
        return False

def test_inference_with_gpu_monitoring(policy):
    """测试推理并监控 GPU"""
    print("\n" + "=" * 60)
    print("测试推理并监控 GPU")
    print("=" * 60)
    
    import numpy as np
    import torch
    import time
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    # 创建模拟观察
    observation = {
        "image": np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8),
        "state": np.random.randn(7).astype(np.float32),
        "instruction": "Pick up the block"
    }
    
    print(f"\n设备: {device}")
    print(f"观察数据形状: image={observation['image'].shape}, state={observation['state'].shape}")
    
    if device == "cuda":
        # 重置显存统计
        torch.cuda.reset_peak_memory_stats()
        initial_memory = torch.cuda.memory_allocated()
        print(f"\n初始显存: {initial_memory / 1024**3:.3f} GB")
    
    # 预热
    print("\n预热推理...")
    with torch.no_grad():
        _ = policy.select_action(observation)
    
    if device == "cuda":
        after_warmup = torch.cuda.memory_allocated()
        print(f"预热后显存: {after_warmup / 1024**3:.3f} GB")
        print(f"显存增加: {(after_warmup - initial_memory) / 1024**3:.3f} GB")
    
    # 正式推理测试
    print("\n执行推理测试（10次）...")
    times = []
    
    for i in range(10):
        start_time = time.time()
        with torch.no_grad():
            action = policy.select_action(observation)
        elapsed = time.time() - start_time
        times.append(elapsed)
        
        if isinstance(action, torch.Tensor):
            action = action.cpu().numpy()
    
    avg_time = sum(times) / len(times)
    print(f"\n✓ 推理完成")
    print(f"  平均推理时间: {avg_time * 1000:.2f} ms")
    print(f"  最快: {min(times) * 1000:.2f} ms")
    print(f"  最慢: {max(times) * 1000:.2f} ms")
    print(f"  动作形状: {action.shape}")
    print(f"  动作范围: [{action.min():.3f}, {action.max():.3f}]")
    
    if device == "cuda":
        peak_memory = torch.cuda.max_memory_allocated()
        current_memory = torch.cuda.memory_allocated()
        print(f"\n  GPU 显存使用:")
        print(f"    峰值显存: {peak_memory / 1024**3:.3f} GB")
        print(f"    当前显存: {current_memory / 1024**3:.3f} GB")
        print(f"    缓存显存: {torch.cuda.memory_reserved() / 1024**3:.3f} GB")
        
        # 判断是否正常
        if peak_memory < 8 * 1024**3:  # 小于 8GB
            print(f"\n  ✓ GPU 显存使用正常（< 8GB）")
        elif peak_memory < 16 * 1024**3:  # 小于 16GB
            print(f"\n  ✓ GPU 显存使用正常（< 16GB）")
        else:
            print(f"\n  ⚠ GPU 显存使用较高（> 16GB）")
    
    return True

def main():
    print("\n" + "=" * 60)
    print("Pi 0.5 模型完整性检查")
    print("=" * 60)
    
    # 1. 检查模型下载
    model_downloaded, model_cache = check_model_download()
    
    # 2. 检查模型访问
    can_access = check_model_access()
    
    # 3. 检查 GPU
    gpu_available = check_gpu_status()
    
    # 4. 检查模型加载
    can_load, policy = check_model_loading()
    
    # 5. 测试推理
    if can_load and policy:
        test_inference_with_gpu_monitoring(policy)
    
    # 总结
    print("\n" + "=" * 60)
    print("检查结果汇总")
    print("=" * 60)
    print(f"模型下载: {'✓ 已下载' if model_downloaded else '✗ 未下载'}")
    print(f"模型访问: {'✓ 可访问' if can_access else '✗ 不可访问'}")
    print(f"GPU 状态: {'✓ 可用' if gpu_available else '⚠ 不可用（使用 CPU）'}")
    print(f"模型加载: {'✓ 成功' if can_load else '✗ 失败'}")
    
    if can_load:
        print("\n🎉 Pi 0.5 模型完整，可以正常进行推理！")
        return 0
    else:
        print("\n⚠ 模型检查未完全通过，请查看上述错误信息")
        return 1

if __name__ == "__main__":
    sys.exit(main())
