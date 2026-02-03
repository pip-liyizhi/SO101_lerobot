#!/bin/bash
# CH340/CH341 驱动检查脚本

echo "=========================================="
echo "CH340/CH341 驱动状态检查"
echo "=========================================="

# 检查内核版本
KERNEL_VERSION=$(uname -r)
echo "内核版本: $KERNEL_VERSION"

# 检查 CH341 驱动
echo ""
echo "1. 检查 CH341 驱动模块:"
if modinfo ch341 > /dev/null 2>&1; then
    echo "   ✓ CH341 驱动已存在"
    echo "   路径: $(modinfo -n ch341)"
else
    echo "   ✗ CH341 驱动未找到"
fi

# 检查驱动是否加载
echo ""
echo "2. 检查驱动加载状态:"
if lsmod | grep -q ch341; then
    echo "   ✓ CH341 驱动已加载"
    lsmod | grep ch341
else
    echo "   ✗ CH341 驱动未加载"
    echo "   运行: sudo modprobe ch341"
fi

# 检查用户权限
echo ""
echo "3. 检查用户权限:"
CURRENT_USER=$(whoami)
if groups $CURRENT_USER | grep -q dialout; then
    echo "   ✓ 用户 $CURRENT_USER 在 dialout 组中"
else
    echo "   ✗ 用户 $CURRENT_USER 不在 dialout 组中"
    echo "   运行: sudo usermod -a -G dialout $CURRENT_USER"
    echo "   然后重新登录"
fi

# 检查 USB 设备
echo ""
echo "4. 检查 USB 串口设备:"
if ls /dev/ttyUSB* > /dev/null 2>&1; then
    echo "   ✓ 找到 USB 串口设备:"
    ls -l /dev/ttyUSB*
else
    echo "   ✗ 未找到 USB 串口设备"
    echo "   请插入 CH340 设备后重试"
fi

# 检查 USB 设备列表
echo ""
echo "5. USB 设备列表:"
lsusb | grep -i "serial\|ch34\|uart" || echo "   未找到相关 USB 设备"

# 检查 udev 规则
echo ""
echo "6. 检查 udev 规则:"
if [ -f "/etc/udev/rules.d/99-ch340.rules" ]; then
    echo "   ✓ udev 规则已存在"
else
    echo "   ✗ udev 规则未配置"
fi

echo ""
echo "=========================================="
