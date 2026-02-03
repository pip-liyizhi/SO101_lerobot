#!/bin/bash
# HIL-SERL 训练监控脚本

cd /home/leaprobotics002/project/lerobot_upstream_ws

echo "=========================================="
echo "HIL-SERL 训练状态监控"
echo "=========================================="
echo ""

# 检查进程
echo "进程状态："
LEARNER_PID=$(ps aux | grep "run_learner.py" | grep python | grep -v grep | awk '{print $2}' | head -1)
ACTOR_PID=$(ps aux | grep "run_actor.py" | grep python | grep -v grep | awk '{print $2}' | head -1)

if [ -n "$LEARNER_PID" ]; then
    echo "✓ Learner 运行中 (PID: $LEARNER_PID)"
else
    echo "✗ Learner 未运行"
fi

if [ -n "$ACTOR_PID" ]; then
    echo "✓ Actor 运行中 (PID: $ACTOR_PID)"
else
    echo "✗ Actor 未运行"
fi

echo ""

# 检查日志
echo "最新日志："
if [ -f "HIL-SERL/outputs/learner_new.log" ]; then
    echo "Learner 日志（最后5行）："
    tail -5 HIL-SERL/outputs/learner_new.log | grep -E "(INFO|ERROR|WARNING)" | tail -3
fi

if [ -f "HIL-SERL/outputs/actor_new.log" ]; then
    echo ""
    echo "Actor 日志（最后5行）："
    tail -5 HIL-SERL/outputs/actor_new.log | grep -E "(INFO|ERROR|WARNING)" | tail -3
fi

echo ""
echo "=========================================="
