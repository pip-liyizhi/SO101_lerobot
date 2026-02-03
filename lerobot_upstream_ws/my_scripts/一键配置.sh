#!/bin/bash
# CH340 一键配置脚本 - 解决所有常见问题

echo "=========================================="
echo "CH340 驱动一键配置"
echo "=========================================="

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "当前目录: $SCRIPT_DIR"
echo ""

# 1. 加载驱动
echo "[1/4] 加载 CH341 驱动..."
if sudo modprobe ch341 2>/dev/null; then
    echo "   ✓ 驱动加载成功"
else
    echo "   ✗ 驱动加载失败，请检查是否有 sudo 权限"
    exit 1
fi

# 2. 检查驱动是否加载
if ! lsmod | grep -q ch341; then
    echo "   ⚠ 警告: 驱动可能未正确加载"
fi

# 3. 添加用户到 dialout 组
echo ""
echo "[2/4] 配置用户权限..."
CURRENT_USER=$(whoami)
if groups $CURRENT_USER | grep -q dialout; then
    echo "   ✓ 用户已在 dialout 组中"
else
    echo "   正在将用户 $CURRENT_USER 添加到 dialout 组..."
    if sudo usermod -a -G dialout $CURRENT_USER; then
        echo "   ✓ 用户已添加到 dialout 组"
        echo "   ⚠ 注意: 需要重新登录才能使权限生效"
    else
        echo "   ✗ 添加用户到组失败"
    fi
fi

# 4. 创建 udev 规则
echo ""
echo "[3/4] 配置 udev 规则..."
UDEV_RULE="/etc/udev/rules.d/99-ch340.rules"
if [ -f "$UDEV_RULE" ]; then
    echo "   ✓ udev 规则已存在"
else
    echo "   正在创建 udev 规则..."
    sudo tee $UDEV_RULE > /dev/null <<EOF
# CH340/CH341 USB 转串口设备规则
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="5523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7522", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="55d3", MODE="0666", GROUP="dialout"
EOF
    if [ $? -eq 0 ]; then
        echo "   ✓ udev 规则已创建"
        sudo udevadm control --reload-rules
        sudo udevadm trigger
    else
        echo "   ✗ 创建 udev 规则失败"
    fi
fi

# 5. 检查设备
echo ""
echo "[4/4] 检查 USB 设备..."
sleep 1  # 等待设备识别

USB_DEVICES=$(ls /dev/ttyUSB* 2>/dev/null)
if [ -n "$USB_DEVICES" ]; then
    echo "   ✓ 找到 USB 串口设备:"
    ls -l /dev/ttyUSB*
    echo ""
    echo "   设置设备权限..."
    for dev in $USB_DEVICES; do
        sudo chmod 666 $dev
        echo "   ✓ $dev 权限已设置"
    done
else
    echo "   ⚠ 未找到 USB 串口设备"
    echo "   可能的原因:"
    echo "   1. 设备未插入"
    echo "   2. 设备需要重新插拔"
    echo "   3. 驱动未正确加载"
    echo ""
    echo "   请尝试:"
    echo "   1. 重新插拔 USB 设备"
    echo "   2. 运行: sudo modprobe ch341"
    echo "   3. 运行: ls -l /dev/ttyUSB*"
fi

echo ""
echo "=========================================="
echo "配置完成！"
echo "=========================================="
echo ""
echo "重要提示:"
echo "1. 如果用户被添加到 dialout 组，请重新登录系统"
echo "2. 或者使用临时方案: sudo chmod 666 /dev/ttyUSB0"
echo "3. 检查设备: ls -l /dev/ttyUSB*"
echo "4. 如果设备未出现，尝试重新插拔 USB 设备"
echo "=========================================="
