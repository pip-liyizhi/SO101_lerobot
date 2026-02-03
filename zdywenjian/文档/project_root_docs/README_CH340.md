# CH340/CH341 驱动安装指南

## 适用于 Ubuntu 24.04

本指南将帮助您在 Ubuntu 24.04 上配置 CH340/CH341 USB 转串口驱动，用于舵机控制。

## 快速安装

运行安装脚本（需要 sudo 权限）：

```bash
sudo ./install_ch340_driver.sh
```

## 手动安装步骤

如果脚本无法运行，可以按照以下步骤手动安装：

### 1. 安装必要的工具和内核头文件

```bash
sudo apt-get update
sudo apt-get install -y build-essential dkms linux-headers-$(uname -r) usbutils
```

### 2. 检查驱动是否已存在

Ubuntu 24.04 的内核通常已经包含了 CH341 驱动，检查方法：

```bash
modinfo ch341
```

如果显示驱动信息，说明驱动已存在。

### 3. 加载驱动模块

```bash
sudo modprobe ch341
```

### 4. 配置用户权限

将当前用户添加到 `dialout` 组，以便访问串口设备：

```bash
sudo usermod -a -G dialout $USER
```

**重要**: 添加用户到组后，需要重新登录或运行以下命令使权限生效：

```bash
newgrp dialout
```

### 5. 配置 udev 规则（可选但推荐）

创建 udev 规则文件以确保设备权限：

```bash
sudo nano /etc/udev/rules.d/99-ch340.rules
```

添加以下内容：

```
# CH340/CH341 USB 转串口设备规则
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="5523", MODE="0666", GROUP="dialout"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7522", MODE="0666", GROUP="dialout"
```

然后重新加载 udev 规则：

```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
```

## 验证安装

### 检查驱动状态

运行检查脚本：

```bash
./check_ch340.sh
```

### 手动检查

1. **检查驱动是否加载**：
   ```bash
   lsmod | grep ch341
   ```

2. **插入 CH340 设备后检查设备**：
   ```bash
   ls -l /dev/ttyUSB*
   ```

3. **查看 USB 设备**：
   ```bash
   lsusb
   ```
   应该能看到类似 `1a86:7523` 的设备（CH340 的 VID:PID）

## 使用设备

设备通常出现在 `/dev/ttyUSB0`（如果有多个设备，可能是 ttyUSB1, ttyUSB2 等）

### 测试串口连接

使用 minicom 测试（需要先安装：`sudo apt-get install minicom`）：

```bash
sudo minicom -D /dev/ttyUSB0 -b 115200
```

按 `Ctrl+A` 然后 `X` 退出。

### Python 示例

```python
import serial

# 打开串口
ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)

# 发送数据
ser.write(b'Hello\n')

# 读取数据
data = ser.readline()
print(data)

# 关闭串口
ser.close()
```

## 常见问题

### 问题 1: 权限被拒绝

**错误**: `Permission denied: /dev/ttyUSB0`

**解决**:
1. 确保用户已添加到 dialout 组：`groups`
2. 重新登录或运行 `newgrp dialout`
3. 检查 udev 规则是否正确配置

### 问题 2: 找不到设备

**错误**: `No such file or directory: /dev/ttyUSB0`

**解决**:
1. 确认设备已插入：`lsusb`
2. 检查驱动是否加载：`lsmod | grep ch341`
3. 如果没有加载，运行：`sudo modprobe ch341`
4. 检查 dmesg：`dmesg | tail -20`

### 问题 3: 驱动未加载

**解决**:
1. 检查内核模块：`modinfo ch341`
2. 手动加载：`sudo modprobe ch341`
3. 如果失败，可能需要编译驱动（较少见）

### 问题 4: 设备断开后无法重连

**解决**:
```bash
sudo modprobe -r ch341
sudo modprobe ch341
```

## 其他常用 USB 转串口驱动

除了 CH340，您可能还需要其他驱动：

- **FTDI**: `sudo modprobe ftdi_sio`
- **PL2303**: `sudo modprobe pl2303`
- **CP210x**: `sudo modprobe cp210x`

这些驱动通常已经包含在 Ubuntu 内核中。

## 参考资源

- CH340 官方文档
- Linux 串口编程指南
- Ubuntu 设备权限配置
