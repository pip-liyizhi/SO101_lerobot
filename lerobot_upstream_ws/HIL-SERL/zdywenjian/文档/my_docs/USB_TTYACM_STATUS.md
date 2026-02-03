# USB ttyACM 设备状态说明

## 当前设备情况

### 检测到的设备

**扩展坞连接情况**：
- 所有设备通过扩展坞连接到 `1-8`（USB Hub）
- 两个机器人手臂连接到 `1-8.2` 分支

#### 设备 1: `/dev/ttyACM0`
- **类型**: CH340 USB 转串口（QinHeng Electronics）
- **型号**: USB Single Serial
- **序列号**: `5AE7045547`
- **USB 位置**: `1-8.2.1:1.0`
- **设备号**: 主设备 166，次设备 0
- **权限**: `rw-rw-rw-` (所有用户可读写)
- **组**: dialout
- **固定设备链接**: `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7045547-if00`
- **路径链接**: `/dev/serial/by-path/pci-0000:00:14.0-usb-0:8.2.1:1.0`

#### 设备 2: `/dev/ttyACM1`
- **类型**: CH340 USB 转串口（QinHeng Electronics）
- **型号**: USB Single Serial
- **序列号**: `5AE7044519`
- **USB 位置**: `1-8.2.2:1.0`
- **设备号**: 主设备 166，次设备 1
- **权限**: `rw-rw-rw-` (所有用户可读写)
- **组**: dialout
- **固定设备链接**: `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7044519-if00`
- **路径链接**: `/dev/serial/by-path/pci-0000:00:14.0-usb-0:8.2.2:1.0`

### 摄像头

摄像头通常使用 `/dev/video*` 设备，不是 ttyACM。可以通过以下命令查看：
```bash
ls -la /dev/video*
```

## 如何识别主臂和从臂

### 方法 1：通过序列号识别（推荐）

使用固定的设备链接，基于序列号：
- **从臂**（Follower）: `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7045547-if00`
- **主臂**（Leader）: `/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7044519-if00`

### 方法 2：通过测试连接

运行测试脚本识别：

```bash
# 测试 ttyACM0
python my_scripts/test_follower_connection.py --port /dev/ttyACM0

# 测试 ttyACM1
python my_scripts/test_follower_connection.py --port /dev/ttyACM1
```

或者使用 lerobot-calibrate 命令测试：
```bash
# 测试从臂
lerobot-calibrate --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=test_follower

# 测试主臂
lerobot-calibrate --robot.type=so101_leader --robot.port=/dev/ttyACM1 --robot.id=test_leader
```

### 方法 3：物理标签

建议在扩展坞或线缆上贴上标签：
- **5AE7045547** → 从臂 (Follower)
- **5AE7044519** → 主臂 (Leader)

## 当前配置建议

根据你之前的命令，建议使用以下配置：

### 选项 A：使用设备号（不推荐，可能变化）

```bash
# 从臂
--robot.port=/dev/ttyACM0

# 主臂
--teleop.port=/dev/ttyACM1
```

**缺点**：如果重新插拔，设备号可能会交换（ttyACM0 变成 ttyACM1）

### 选项 B：使用序列号链接（推荐，稳定）

```bash
# 从臂
--robot.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7045547-if00

# 主臂
--teleop.port=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5AE7044519-if00
```

**优点**：即使重新插拔，设备编号交换，也能正确识别

## 设备识别脚本

创建了一个快速识别脚本：

```bash
#!/bin/bash
echo "======================================"
echo "USB 串口设备识别"
echo "======================================"

for port in /dev/ttyACM0 /dev/ttyACM1; do
    if [ -e "$port" ]; then
        serial=$(udevadm info -q property -n "$port" | grep "ID_SERIAL_SHORT" | cut -d'=' -f2)
        location=$(udevadm info -q property -n "$port" | grep "DEVPATH" | grep -o "1-8\.2\.[0-9]" | head -1)
        stable_link="/dev/serial/by-id/usb-1a86_USB_Single_Serial_${serial}-if00"
        
        echo ""
        echo "设备: $port"
        echo "  序列号: $serial"
        echo "  位置: $location"
        echo "  稳定链接: $stable_link"
    fi
done
```

## 常见问题

### Q: 为什么有两个 ttyACM 设备？
A: 因为有两个机器人手臂（主臂和从臂），每个都有自己的 USB 转串口芯片。

### Q: 设备号会变化吗？
A: 是的，如果重新插拔设备或重启系统，ttyACM0 和 ttyACM1 可能会交换。建议使用基于序列号的固定链接。

### Q: 如何确定哪个是主臂哪个是从臂？
A: 
1. 通过序列号识别（最可靠）
2. 运行测试命令检查
3. 物理标记设备

### Q: 扩展坞会影响连接吗？
A: 通常不会，但扩展坞质量可能影响通信稳定性。如果遇到通信问题，建议：
- 使用高质量扩展坞
- 避免使用过多的 USB 设备
- 确保扩展坞供电充足

### Q: 摄像头显示在哪里？
A: 摄像头不使用 ttyACM 设备，而是使用 `/dev/video*` 设备。检查命令：
```bash
ls -la /dev/video*
v4l2-ctl --list-devices  # 需要安装 v4l-utils
```

## 建议的最佳实践

1. **使用固定设备链接**：在脚本中使用 `/dev/serial/by-id/...` 而不是 `/dev/ttyACM*`
2. **物理标记**：在扩展坞端口或线缆上贴上标签
3. **测试脚本**：创建测试脚本验证连接
4. **备份配置**：记录每个设备的序列号和用途

## 查看实时设备状态

```bash
# 查看所有 ttyACM 设备
ls -la /dev/ttyACM*

# 查看设备详细信息
udevadm info -q all -n /dev/ttyACM0
udevadm info -q all -n /dev/ttyACM1

# 查看 USB 设备树
lsusb -t

# 查看设备链接
ls -la /dev/serial/by-id/
```

## 更新配置

如果确认了主从臂的设备映射，可以更新你的脚本和配置文件，使用固定设备链接。
