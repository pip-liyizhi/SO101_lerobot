#!/bin/bash
# CH340 快速配置脚本 - 需要 sudo 权限

echo "=========================================="
echo "CH340 快速配置"
echo "=========================================="

# 1. 加载驱动
echo "1. 加载 CH341 驱动..."
sudo modprobe ch341
if [ $? -eq 0 ]; then
    echo "   ✓ 驱动加载成功"
else
    echo "   ✗ 驱动加载失败"
    exit 1
fi

# 2. 添加用户到 dialout 组
echo ""
echo "2. 配置用户权限..."
CURRENT_USER=$(whoami)
sudo usermod -a -G dialout $CURRENT_USER
echo "   ✓ 用户 $CURRENT_USER 已添加到 dialout 组"

# 3. 创建 udev 规则
echo ""
echo "3. 配置 udev 规则..."
sudo tee /etc/udev/rules.d/99-ch340.rules > /dev/null <<EOF
# CH340/CH341 USB 转串口设备规则
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="5523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7522", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="55d3", MODE="0666", GROUP="dialout"
EOF
sudo udevadm control --reload-rules
sudo udevadm trigger
echo "   ✓ udev 规则已配置"

echo ""
echo "=========================================="
echo "配置完成！"
echo "=========================================="
echo ""
echo "重要提示:"
echo "1. 请重新登录或运行: newgrp dialout"
echo "2. 然后检查设备: ls -l /dev/ttyUSB*"
echo "3. 如果设备已连接，应该能看到 /dev/ttyUSB0"
echo "=========================================="
