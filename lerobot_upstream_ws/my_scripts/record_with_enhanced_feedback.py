#!/usr/bin/env python3
"""
增强的数据采集脚本 - 添加 Enter 键支持和回合数显示
不修改核心源代码，通过包装和补丁实现
"""

import sys
import subprocess
import re
import threading
from pathlib import Path

# 加载键盘补丁（添加 Enter 键支持）
try:
    patch_path = Path(__file__).parent / "patch_record_keyboard.py"
    if patch_path.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("patch_record_keyboard", patch_path)
        patch_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patch_module)
        patch_module.apply_patches()
        print("✓ 已加载键盘增强补丁（Enter 键支持）")
except Exception as e:
    print(f"⚠ 警告: 无法加载键盘补丁: {e}")

# 导入 lerobot_record（必须在打补丁之后）
from lerobot.scripts.lerobot_record import record, main as record_main


class EpisodeProgressMonitor:
    """监控并显示数据采集进度"""
    
    def __init__(self, num_episodes):
        self.num_episodes = num_episodes
        self.current_episode = 0
        self.lock = threading.Lock()
    
    def update_episode(self, episode_num):
        """更新当前回合数"""
        with self.lock:
            self.current_episode = episode_num
            print(f"\n{'='*70}")
            print(f"📹 开始录制第 {episode_num + 1}/{self.num_episodes} 回合")
            print(f"{'='*70}")
            print(f"提示：")
            print(f"  - 按 Enter 键或 →（右箭头）提前结束当前回合")
            print(f"  - 按 ←（左箭头）取消当前回合并重新录制")
            print(f"  - 按 ESC 键停止数据采集")
            print(f"{'='*70}\n")
    
    def episode_completed(self, episode_num):
        """回合完成"""
        with self.lock:
            print(f"\n{'='*70}")
            print(f"✓ 第 {episode_num + 1}/{self.num_episodes} 回合录制完成")
            print(f"{'='*70}\n")


def monitor_output(process, monitor):
    """监控进程输出，提取回合信息"""
    episode_pattern = re.compile(r'Recording episode (\d+)', re.IGNORECASE)
    episode_saved_pattern = re.compile(r'Episode.*saved|save.*episode', re.IGNORECASE)
    
    for line in iter(process.stdout.readline, ''):
        if not line:
            break
        
        # 打印原始输出
        print(line.rstrip())
        sys.stdout.flush()
        
        # 检测回合开始
        match = episode_pattern.search(line)
        if match:
            try:
                episode_num = int(match.group(1))
                monitor.update_episode(episode_num)
            except (ValueError, IndexError):
                pass
        
        # 检测回合保存
        if episode_saved_pattern.search(line):
            # 尝试从上下文推断回合数
            monitor.episode_completed(monitor.current_episode)


def main():
    """主函数"""
    # 解析命令行参数
    if len(sys.argv) > 1:
        # 如果有参数，直接传递给 lerobot-record
        # 但我们需要先提取 num_episodes
        num_episodes = 5  # 默认值
        for arg in sys.argv[1:]:
            if '--dataset.num_episodes=' in arg:
                try:
                    num_episodes = int(arg.split('=')[1])
                except (ValueError, IndexError):
                    pass
        
        monitor = EpisodeProgressMonitor(num_episodes)
        
        # 使用 subprocess 运行，以便监控输出
        cmd = ['python', '-m', 'lerobot.scripts.lerobot_record'] + sys.argv[1:]
        
        # 设置环境变量，确保补丁生效
        import os
        env = os.environ.copy()
        
        # 运行命令并监控输出
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1,
            env=env
        )
        
        # 在单独线程中监控输出
        monitor_thread = threading.Thread(
            target=monitor_output,
            args=(process, monitor),
            daemon=True
        )
        monitor_thread.start()
        
        # 等待进程完成
        return_code = process.wait()
        sys.exit(return_code)
    else:
        # 没有参数，直接调用原始 main
        record_main()


if __name__ == "__main__":
    main()
