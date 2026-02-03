#!/usr/bin/env python3
"""快速测试本机 Learner 的 Ready RPC 是否可达（用于排查 Actor 卡在 Send ready）。"""
import sys
import grpc
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# 使用 lerobot 的 transport 定义
from lerobot.transport import services_pb2, services_pb2_grpc

def main():
    host, port = "127.0.0.1", 50051
    channel = grpc.insecure_channel(f"{host}:{port}", options=[
        ("grpc.keepalive_timeout_ms", 5000),
        ("grpc.keepalive_time_ms", 1000),
    ])
    stub = services_pb2_grpc.LearnerServiceStub(channel)
    try:
        r = stub.Ready(services_pb2.Empty(), timeout=5.0)
        print(f"OK: Learner Ready() 已响应 (同机 {host}:{port})")
        return 0
    except grpc.RpcError as e:
        print(f"FAIL: Ready() 调用失败: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
