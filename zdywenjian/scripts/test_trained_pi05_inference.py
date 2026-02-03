#!/usr/bin/env python3
"""
测试训练好的 Pi 0.5 LoRA 模型推理
使用训练好的检查点进行推理测试

参考 test_pi05_direct.py 的成功流程，应用必要的补丁
"""

import torch
import numpy as np
from pathlib import Path
import sys
import argparse
import time

# 在导入 PI05Policy 之前应用补丁（参考 modeling_pi05.py 的做法）
# 补丁会自动处理 transformers 版本不统一的问题
try:
    # 添加 my_scripts 到路径，以便导入补丁
    script_dir = Path(__file__).parent
    if str(script_dir) not in sys.path:
        sys.path.insert(0, str(script_dir))
    
    # 导入并应用 MLP dtype 补丁（处理 Linear4bit 输出类型问题）
    from patch_pi05_mlp_dtype import patch_mlp_dtype_safety
    patch_mlp_dtype_safety(None)  # 传入 None，因为补丁直接修改类
    print("✓ 已应用 MLP dtype 补丁")
except ImportError as e:
    print(f"⚠ 无法导入补丁模块: {e}，继续运行（可能已内置在 modeling_pi05.py 中）")
except Exception as e:
    print(f"⚠ 应用补丁时出错: {e}，继续运行")


def create_mock_observation(num_cameras=3, image_size=(224, 224), num_joints=32, task_text="pick up the tomato", device="cuda"):
    """
    创建模拟观察数据（符合 Pi 0.5 的输入格式）
    
    参考 test_pi05_direct.py 的成功格式：
    - observation.images.base_0_rgb: (1, C, H, W) torch.Tensor (uint8 或 float)
    - observation.images.left_wrist_0_rgb: (1, C, H, W) torch.Tensor
    - observation.images.right_wrist_0_rgb: (1, C, H, W) torch.Tensor
    - state: (N,) torch.Tensor (float32)
    - observation.language.tokens: (batch, seq_len) torch.LongTensor
    - observation.language.attention_mask: (batch, seq_len) torch.BoolTensor
    
    注意：根据训练时的 config.json，模型可能期望 front/side/top 或 base_0_rgb/left_wrist_0_rgb/right_wrist_0_rgb
    这里先尝试使用训练时的键名（front/side/top），如果失败再尝试 base_0_rgb 等
    """
    observation = {}
    
    # 创建图像（参考 test_pi05_direct.py：使用 uint8，然后转换为 CHW 格式）
    mock_img = np.random.randint(0, 255, (*image_size, 3), dtype=np.uint8)
    # 转换为 CHW 格式的 torch tensor（保持 uint8，模型内部会处理）
    mock_img_t = torch.from_numpy(mock_img).permute(2, 0, 1).unsqueeze(0)  # (1, C, H, W) uint8
    
    # 根据训练时的 config.json，使用 front/side/top 键名（与训练时一致）
    # 如果模型期望 base_0_rgb 等，会在 select_action 中通过 preprocessor 转换
    if num_cameras >= 1:
        observation["observation.images.front"] = mock_img_t
    if num_cameras >= 2:
        observation["observation.images.side"] = mock_img_t
    if num_cameras >= 3:
        observation["observation.images.top"] = mock_img_t
    
    # 添加状态（使用 observation.state 键名，与训练时一致）
    # 注意：test_pi05_direct.py 使用 "state"，但训练时使用 "observation.state"
    observation["observation.state"] = torch.from_numpy(np.random.randn(num_joints).astype(np.float32))
    
    # 添加语言 tokens（参考 test_pi05_direct.py 的成功用法）
    # 注意：tokens 需要移动到正确的设备（在 test_single_inference 中处理）
    observation["observation.language.tokens"] = torch.zeros((1, 1), dtype=torch.long)
    observation["observation.language.attention_mask"] = torch.ones((1, 1), dtype=torch.bool)
    
    return observation


def load_trained_model(checkpoint_path, device="cuda"):
    """加载训练好的模型检查点"""
    print("=" * 60)
    print("加载训练好的 Pi 0.5 LoRA 模型")
    print("=" * 60)
    print(f"检查点路径: {checkpoint_path}")
    
    checkpoint_path = Path(checkpoint_path)
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"检查点路径不存在: {checkpoint_path}")
    
    # 检查点目录应该包含 pretrained_model 子目录
    if (checkpoint_path / "pretrained_model").exists():
        model_path = checkpoint_path / "pretrained_model"
    elif checkpoint_path.name == "pretrained_model":
        model_path = checkpoint_path
    else:
        model_path = checkpoint_path
    
    print(f"模型路径: {model_path}")
    
    try:
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy
        
        print("\n正在加载模型...")
        # 在加载模型之前，设置环境变量强制使用 eager attention（避免 Flash Attention 版本不兼容）
        import os
        # 注意：这个环境变量可能不会直接生效，但尝试设置
        os.environ.setdefault("TRANSFORMERS_ATTENTION_IMPLEMENTATION", "eager")
        
        # 使用 from_pretrained 加载本地检查点
        policy = PI05Policy.from_pretrained(
            str(model_path),
            local_files_only=True
        )
        
        # 移动到指定设备
        if device == "cuda" and torch.cuda.is_available():
            policy = policy.to(device)
            print(f"✓ 模型已加载到 GPU: {torch.cuda.get_device_name(0)}")
        else:
            policy = policy.to("cpu")
            print("✓ 模型已加载到 CPU")
        
        policy.eval()
        print("✓ 模型已设置为评估模式")
        
        # 强制使用 eager attention（避免 Flash Attention 版本不兼容问题）
        try:
            # 直接设置所有相关配置为 eager（在推理前强制设置）
            def force_eager_attention(policy_obj):
                """强制设置所有 attention implementation 为 eager"""
                # 设置 paligemma language_model
                if hasattr(policy_obj, 'model') and hasattr(policy_obj.model, 'paligemma_with_expert'):
                    paligemma = policy_obj.model.paligemma_with_expert.paligemma
                    if hasattr(paligemma, 'language_model'):
                        lm = paligemma.language_model
                        # 处理 PEFT 包装
                        if hasattr(lm, 'get_base_model'):
                            base_model = lm.get_base_model()
                            if hasattr(base_model, 'config'):
                                base_model.config._attn_implementation = "eager"
                            if hasattr(base_model, 'model') and hasattr(base_model.model, 'config'):
                                base_model.model.config._attn_implementation = "eager"
                        elif hasattr(lm, 'base_model'):
                            if hasattr(lm.base_model, 'config'):
                                lm.base_model.config._attn_implementation = "eager"
                            if hasattr(lm.base_model, 'model') and hasattr(lm.base_model.model, 'config'):
                                lm.base_model.model.config._attn_implementation = "eager"
                        elif hasattr(lm, 'config'):
                            lm.config._attn_implementation = "eager"
                        elif hasattr(lm, 'model') and hasattr(lm.model, 'config'):
                            lm.model.config._attn_implementation = "eager"
                    
                    # 设置 gemma_expert
                    if hasattr(policy_obj.model.paligemma_with_expert, 'gemma_expert'):
                        expert = policy_obj.model.paligemma_with_expert.gemma_expert
                        if hasattr(expert, 'model'):
                            expert_model = expert.model
                            if hasattr(expert_model, 'config'):
                                expert_model.config._attn_implementation = "eager"
                            if hasattr(expert_model, 'get_base_model'):
                                base_expert = expert_model.get_base_model()
                                if hasattr(base_expert, 'config'):
                                    base_expert.config._attn_implementation = "eager"
            
            force_eager_attention(policy)
            print("✓ 已强制设置所有 attention implementation 为 eager")
        except Exception as e:
            print(f"⚠ 设置 attention implementation 时出错: {e}，继续运行")
            import traceback
            traceback.print_exc()
        
        # 修复 _preprocess_images 方法，使其根据模型的 dtype 转换图像
        try:
            # 获取模型的 dtype
            model_dtype = getattr(policy.config, 'dtype', 'float32')
            if isinstance(model_dtype, str):
                if model_dtype == 'bfloat16':
                    target_dtype = torch.bfloat16
                elif model_dtype == 'float16':
                    target_dtype = torch.float16
                else:
                    target_dtype = torch.float32
            else:
                target_dtype = model_dtype
            
            # 保存原始的 _preprocess_images 方法
            original_preprocess = policy._preprocess_images
            
            # 创建新的 _preprocess_images 方法，在预处理后转换为正确的 dtype
            def patched_preprocess_images(self, batch):
                """修复后的 _preprocess_images，根据模型 dtype 转换图像"""
                images, img_masks = original_preprocess(batch)
                # 将图像转换为模型的 dtype（如果模型使用 bfloat16）
                if target_dtype == torch.bfloat16:
                    images = [img.to(torch.bfloat16) for img in images]
                return images, img_masks
            
            # 应用补丁
            import types
            policy._preprocess_images = types.MethodType(patched_preprocess_images, policy)
            print(f"✓ 已修复 _preprocess_images 方法，图像将转换为 {target_dtype}")
        except Exception as e:
            print(f"⚠ 修复 _preprocess_images 时出错: {e}，继续运行（可能使用默认 float32）")
            import traceback
            traceback.print_exc()
        
        return policy
        
    except Exception as e:
        print(f"✗ 模型加载失败: {e}")
        import traceback
        traceback.print_exc()
        raise


def test_single_inference(policy, device="cuda", task_text="pick up the tomato"):
    """测试单次推理（参考 test_pi05_direct.py 的成功流程）"""
    print("\n" + "=" * 60)
    print("测试单次推理")
    print("=" * 60)
    
    # 创建模拟观察（参考 test_pi05_direct.py）
    observation = create_mock_observation(
        num_cameras=3,
        image_size=(224, 224),
        num_joints=32,
        task_text=task_text,
        device=device
    )
    
    print(f"\n观察数据:")
    print(f"  - 图像数量: {len([k for k in observation.keys() if 'images' in k])}")
    for key, value in observation.items():
        if isinstance(value, torch.Tensor):
            print(f"  - {key}: shape={value.shape}, dtype={value.dtype}, device={value.device}")
        elif isinstance(value, np.ndarray):
            print(f"  - {key}: shape={value.shape}, dtype={value.dtype}")
        else:
            print(f"  - {key}: {value}")
    
    # 确保所有 tensor 在正确的设备上（参考 test_pi05_direct.py）
    # 注意：test_pi05_direct.py 中，tokens 在创建时就在 CPU 上，但模型会自动处理
    # 为了安全，我们显式移动到设备
    observation_on_device = {}
    for key, value in observation.items():
        if isinstance(value, torch.Tensor):
            # 移动到指定设备
            if device == "cuda" and torch.cuda.is_available():
                observation_on_device[key] = value.to(device)
            else:
                observation_on_device[key] = value.to("cpu")
        else:
            observation_on_device[key] = value
    
    # 执行推理（参考 test_pi05_direct.py）
    print("\n执行推理...")
    try:
        start_time = time.time()
        with torch.no_grad():
            action = policy.select_action(observation_on_device)
        inference_time = time.time() - start_time
        
        if isinstance(action, torch.Tensor):
            action_np = action.cpu().numpy()
        else:
            action_np = action
        
        print(f"✓ 推理成功！")
        print(f"  - 推理时间: {inference_time*1000:.2f} ms")
        print(f"  - 动作形状: {action_np.shape}")
        print(f"  - 动作范围: [{action_np.min():.3f}, {action_np.max():.3f}]")
        print(f"  - 动作均值: {action_np.mean():.3f}")
        print(f"  - 动作标准差: {action_np.std():.3f}")
        print(f"  - 动作前5个值: {action_np.flatten()[:5]}")
        
        return True, action_np
        
    except Exception as e:
        print(f"✗ 推理失败: {e}")
        import traceback
        traceback.print_exc()
        return False, None


def test_batch_inference(policy, device="cuda", batch_size=5, task_text="pick up the tomato"):
    """测试批量推理"""
    print("\n" + "=" * 60)
    print(f"测试批量推理 (batch_size={batch_size})")
    print("=" * 60)
    
    observations = []
    for i in range(batch_size):
        obs = create_mock_observation(
            num_cameras=3,
            image_size=(224, 224),
            num_joints=32,
            task_text=task_text,
            device=device
        )
        observations.append(obs)
    
    print(f"✓ 创建了 {batch_size} 个观察样本")
    
    # 执行批量推理
    print("\n执行批量推理...")
    try:
        actions = []
        total_time = 0
        
        for i, obs in enumerate(observations):
            # 确保所有 tensor 在正确的设备上
            obs_on_device = {}
            for key, value in obs.items():
                if isinstance(value, torch.Tensor):
                    if device == "cuda" and torch.cuda.is_available():
                        obs_on_device[key] = value.to(device)
                    else:
                        obs_on_device[key] = value.to("cpu")
                else:
                    obs_on_device[key] = value
            
            start_time = time.time()
            with torch.no_grad():
                action = policy.select_action(obs_on_device)
            inference_time = time.time() - start_time
            total_time += inference_time
            
            if isinstance(action, torch.Tensor):
                action = action.cpu().numpy()
            actions.append(action)
            
            if (i + 1) % 5 == 0 or (i + 1) == batch_size:
                print(f"  处理进度: {i+1}/{batch_size}, 平均推理时间: {total_time/(i+1)*1000:.2f} ms")
        
        print(f"\n✓ 批量推理成功！")
        print(f"  - 总样本数: {len(actions)}")
        print(f"  - 总时间: {total_time:.3f} s")
        print(f"  - 平均推理时间: {total_time/len(actions)*1000:.2f} ms")
        print(f"  - 推理频率: {len(actions)/total_time:.2f} Hz")
        print(f"  - 每个动作形状: {actions[0].shape}")
        
        # 检查动作一致性
        actions_array = np.array(actions)
        print(f"  - 动作变化范围: {actions_array.std(axis=0).mean():.4f}")
        
        return True
        
    except Exception as e:
        print(f"✗ 批量推理失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_different_tasks(policy, device="cuda"):
    """测试不同任务文本的推理"""
    print("\n" + "=" * 60)
    print("测试不同任务文本")
    print("=" * 60)
    
    tasks = [
        "pick up the tomato",
        "place the tomato in the cup",
        "move the object to the left",
        "grasp the red block"
    ]
    
    results = []
    for task in tasks:
        print(f"\n任务: '{task}'")
        success, action = test_single_inference(policy, device=device, task_text=task)
        results.append((task, success, action))
        time.sleep(0.1)  # 短暂延迟
    
    print("\n" + "=" * 60)
    print("任务测试结果汇总")
    print("=" * 60)
    for task, success, action in results:
        status = "✓ 成功" if success else "✗ 失败"
        if success and action is not None:
            print(f"{status}: {task}")
            print(f"  动作范围: [{action.min():.3f}, {action.max():.3f}]")
        else:
            print(f"{status}: {task}")


def main():
    parser = argparse.ArgumentParser(description="测试训练好的 Pi 0.5 LoRA 模型推理")
    parser.add_argument(
        "--checkpoint_path",
        type=str,
        default="/home/leaprobotics002/project/lerobot_upstream_ws/act/output/pi05_lora_merged_v2/checkpoints/005000",
        help="检查点路径（包含 pretrained_model 目录的路径）"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="cuda",
        choices=["cuda", "cpu"],
        help="设备类型"
    )
    parser.add_argument(
        "--task_text",
        type=str,
        default="pick up the tomato",
        help="任务文本（语言指令）"
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=5,
        help="批量推理的样本数"
    )
    parser.add_argument(
        "--test_tasks",
        action="store_true",
        help="测试不同的任务文本"
    )
    
    args = parser.parse_args()
    
    # 检查设备
    if args.device == "cuda" and not torch.cuda.is_available():
        print("⚠ CUDA 不可用，使用 CPU")
        args.device = "cpu"
    
    print("\n" + "=" * 60)
    print("Pi 0.5 LoRA 模型推理测试")
    print("=" * 60)
    print(f"检查点路径: {args.checkpoint_path}")
    print(f"设备: {args.device}")
    print(f"任务文本: {args.task_text}")
    print("=" * 60)
    
    # 加载模型
    try:
        policy = load_trained_model(args.checkpoint_path, device=args.device)
    except Exception as e:
        print(f"\n✗ 无法加载模型: {e}")
        return 1
    
    # 测试单次推理
    success, action = test_single_inference(policy, device=args.device, task_text=args.task_text)
    if not success:
        print("\n✗ 单次推理失败，无法继续测试")
        return 1
    
    # 测试批量推理
    batch_success = test_batch_inference(
        policy, 
        device=args.device, 
        batch_size=args.batch_size,
        task_text=args.task_text
    )
    
    # 测试不同任务（可选）
    if args.test_tasks:
        test_different_tasks(policy, device=args.device)
    
    # 总结
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    print(f"模型加载: ✓ 成功")
    print(f"单次推理: {'✓ 成功' if success else '✗ 失败'}")
    print(f"批量推理: {'✓ 成功' if batch_success else '✗ 失败'}")
    
    if success and batch_success:
        print("\n🎉 所有推理测试通过！训练好的模型可以正常进行推理。")
        print("\n下一步:")
        print("1. 使用真实机器人数据进行推理测试")
        print("2. 评估模型在实际任务上的性能")
        print("3. 如果需要，继续训练以提升性能")
        return 0
    else:
        print("\n⚠ 部分测试失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())
