#!/bin/bash
# CH340/CH341 驱动安装和配置脚本
# 适用于 Ubuntu 24.04

set -e

echo "=========================================="
echo "CH340/CH341 驱动配置脚本"
echo "适用于 Ubuntu 24.04"
echo "=========================================="

# 获取当前内核版本
KERNEL_VERSION=$(uname -r)
echo "当前内核版本: $KERNEL_VERSION"

# 1. 安装必要的工具和内核头文件
echo ""
echo "[1/5] 安装必要的工具和内核头文件..."
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    dkms \
    linux-headers-${KERNEL_VERSION} \
    usbutils \
    udev

# 2. 检查 CH341 驱动是否已存在
echo ""
echo "[2/5] 检查 CH341 驱动..."
if modinfo ch341 > /dev/null 2>&1; then
    echo "✓ CH341 驱动已存在于内核中"
    echo "  驱动路径: $(modinfo -n ch341)"
else
    echo "✗ CH341 驱动未找到，需要编译安装"
    # 这里可以添加从源码编译的逻辑
fi

# 3. 加载驱动模块
echo ""
echo "[3/5] 加载 CH341 驱动模块..."
if lsmod | grep -q ch341; then
    echo "✓ CH341 驱动已加载"
else
    echo "正在加载 CH341 驱动..."
    sudo modprobe ch341
    if [ $? -eq 0 ]; then
        echo "✓ CH341 驱动加载成功"
    else
        echo "✗ CH341 驱动加载失败"
        exit 1
    fi
fi

# 4. 配置用户权限（将用户添加到 dialout 组）
echo ""
echo "[4/5] 配置用户权限..."
CURRENT_USER=$(whoami)
if groups $CURRENT_USER | grep -q dialout; then
    echo "✓ 用户 $CURRENT_USER 已在 dialout 组中"
else
    echo "正在将用户 $CURRENT_USER 添加到 dialout 组..."
    sudo usermod -a -G dialout $CURRENT_USER
    echo "✓ 用户已添加到 dialout 组"
    echo "  注意: 需要重新登录才能使权限生效"
fi

# 5. 创建 udev 规则（可选，确保设备权限）
echo ""
echo "[5/5] 配置 udev 规则..."
UDEV_RULE="/etc/udev/rules.d/99-ch340.rules"
if [ -f "$UDEV_RULE" ]; then
    echo "✓ udev 规则已存在"
else
    echo "正在创建 udev 规则..."
    sudo tee $UDEV_RULE > /dev/null <<EOF
# CH340/CH341 USB 转串口设备规则
# 允许所有用户访问 CH340/CH341 设备
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="5523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7522", MODE="0666", GROUP="dialout"
EOF
    echo "✓ udev 规则已创建"
    sudo udevadm control --reload-rules
    sudo udevadm trigger
fi

# 6. 检查 USB 设备
echo ""
echo "=========================================="
echo "配置完成！"
echo "=========================================="
echo ""
echo "当前 USB 串口设备:"
ls -l /dev/ttyUSB* 2>/dev/null || echo "  未检测到 USB 串口设备（请插入 CH340 设备）"
echo ""
echo "已加载的 USB 串口驱动:"
lsmod | grep -E "ch341|ftdi|pl2303|cp210x" || echo "  无相关驱动加载"
echo ""
echo "USB 设备列表:"
lsusb | grep -i "serial\|ch34\|uart" || echo "  未找到相关 USB 设备"
echo ""
echo "=========================================="
echo "使用说明:"
echo "1. 如果用户被添加到 dialout 组，请重新登录或运行: newgrp dialout"
echo "2. 插入 CH340 设备后，设备通常出现在 /dev/ttyUSB0"
echo "3. 检查设备: ls -l /dev/ttyUSB*"
echo "4. 测试连接: sudo minicom -D /dev/ttyUSB0 -b 115200"
echo "=========================================="
