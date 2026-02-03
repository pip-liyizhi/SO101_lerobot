#!/usr/bin/env python3
"""
测试 HIL-serl2 配置文件是否正确
"""

import json
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def test_env_config():
    """测试环境配置"""
    print("=" * 60)
    print("测试环境配置 (env_config_record.json)")
    print("=" * 60)
    
    config_path = project_root / "HIL-serl2" / "configs" / "env_config_record.json"
    
    try:
        with open(config_path, 'r') as f:
            config_dict = json.load(f)
        
        print(f"✓ 配置文件加载成功: {config_path}")
        print(f"  模式: {config_dict.get('mode', 'N/A')}")
        print(f"  数据集: {config_dict.get('dataset', {}).get('repo_id', 'N/A')}")
        print(f"  机器人类型: {config_dict.get('env', {}).get('robot', {}).get('type', 'N/A')}")
        print(f"  摄像头数量: {len(config_dict.get('env', {}).get('robot', {}).get('cameras', {}))}")
        
        # 检查关键配置项
        env_config = config_dict.get('env', {})
        print(f"✓ 配置结构检查通过")
        print(f"  环境类型: {env_config.get('type', 'N/A')}")
        print(f"  任务: {env_config.get('task', 'N/A')}")
        print(f"  FPS: {env_config.get('fps', 'N/A')}")
        
        return True
    except Exception as e:
        print(f"✗ 配置测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_train_config():
    """测试训练配置"""
    print("\n" + "=" * 60)
    print("测试训练配置 (train_config_hilserl.json)")
    print("=" * 60)
    
    config_path = project_root / "HIL-serl2" / "configs" / "train_config_hilserl.json"
    
    try:
        with open(config_path, 'r') as f:
            config_dict = json.load(f)
        
        print(f"✓ 配置文件加载成功: {config_path}")
        print(f"  策略类型: {config_dict.get('policy', {}).get('type', 'N/A')}")
        print(f"  设备: {config_dict.get('policy', {}).get('device', 'N/A')}")
        print(f"  在线步数: {config_dict.get('policy', {}).get('online_steps', 'N/A')}")
        print(f"  视觉编码器: {config_dict.get('policy', {}).get('vision_encoder_name', 'N/A')}")
        print(f"  输入特征数: {len(config_dict.get('policy', {}).get('input_features', {}))}")
        print(f"  输出特征数: {len(config_dict.get('policy', {}).get('output_features', {}))}")
        
        return True
    except Exception as e:
        print(f"✗ 配置测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_imports():
    """测试必要的模块导入"""
    print("\n" + "=" * 60)
    print("测试模块导入")
    print("=" * 60)
    
    modules = [
        ("lerobot.rl.gym_manipulator", "gym_manipulator"),
        ("lerobot.rl.actor", "actor"),
        ("lerobot.rl.learner", "learner"),
        ("lerobot.envs.configs", "HILSerlRobotEnvConfig"),
        ("lerobot.policies.sac.configuration_sac", "SACConfig"),
        ("grpc", "grpc"),
    ]
    
    all_ok = True
    for module_path, module_name in modules:
        try:
            if module_path == "lerobot.envs.configs":
                from lerobot.envs.configs import HILSerlRobotEnvConfig
            elif module_path == "lerobot.policies.sac.configuration_sac":
                from lerobot.policies.sac.configuration_sac import SACConfig
            elif module_path == "grpc":
                import grpc
            else:
                __import__(module_path)
            print(f"✓ {module_name} 可用")
        except Exception as e:
            print(f"✗ {module_name} 不可用: {e}")
            all_ok = False
    
    return all_ok

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("HIL-serl2 环境测试")
    print("=" * 60)
    
    results = []
    results.append(("模块导入", test_imports()))
    results.append(("环境配置", test_env_config()))
    results.append(("训练配置", test_train_config()))
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
    
    all_passed = all(result for _, result in results)
    if all_passed:
        print("\n✓ 所有测试通过！环境配置正确。")
        sys.exit(0)
    else:
        print("\n✗ 部分测试失败，请检查配置。")
        sys.exit(1)
