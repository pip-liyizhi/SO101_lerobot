# 安全的黑屏摄像头解决方案（不修改源码）

## 设计原则

✅ **不修改 LeRobot 源码**  
✅ **使用观察处理器（ObservationProcessor）**  
✅ **通过包装函数和猴子补丁实现**  
✅ **易于恢复和移除**

## 实现方式

### 1. 自定义观察处理器

`black_cameras_processor.py` - 创建了一个自定义的观察处理器步骤：
- 继承自 `ObservationProcessorStep`
- 注册到 `ProcessorStepRegistry`
- 自动为缺失的摄像头添加黑屏图像

### 2. 包装函数

`safe_black_cameras_setup.py` - 提供安全的设置函数：
- `make_robot_observation_processor_with_black_cameras()` - 创建带黑屏摄像头支持的观察处理器
- `make_default_processors_with_black_cameras()` - 创建带黑屏摄像头支持的默认处理器
- `patch_lerobot_record_for_black_cameras()` - 为 `lerobot_record` 打补丁（不修改源码）

### 3. 包装脚本

`lerobot_record_with_black_cameras.py` - 包装 `lerobot-record` 命令：
- 在运行前自动加载黑屏摄像头支持
- 不修改源码，只通过运行时补丁

## 工作原理

1. **只配置一个物理摄像头** (`base_0_rgb`)
2. **观察处理器自动添加黑屏图像**：
   - 在观察处理管道中，检查是否缺少 `left_wrist_0_rgb` 或 `right_wrist_0_rgb`
   - 如果缺少，自动添加黑屏图像（尺寸与 `base_0_rgb` 相同）
3. **Pi0.5 收到三个输入**：一个真实图像 + 两个黑屏图像

## 文件结构

```
my_scripts/
├── black_cameras_processor.py          # 自定义观察处理器（不修改源码）
├── safe_black_cameras_setup.py         # 安全的设置函数（包装，不修改源码）
├── lerobot_record_with_black_cameras.py # 包装脚本
└── deploy_pi05_with_camera.py          # 部署脚本（已修改，使用包装脚本）
```

## 使用方法

直接运行部署脚本即可：

```bash
cd /home/leaprobotics002/project/lerobot_upstream_ws
source venv_gpu/bin/activate

python my_scripts/deploy_pi05_with_camera.py \
    --robot_port /dev/ttyACM0 \
    --robot_id my_so101_follower \
    --camera_index 0 \
    --task_description "Pick up the block" \
    --device cuda \
    --frequency 10.0
```

## 如何移除

如果以后不需要黑屏摄像头支持，只需：

1. **删除相关文件**（可选）：
   - `my_scripts/black_cameras_processor.py`
   - `my_scripts/safe_black_cameras_setup.py`
   - `my_scripts/lerobot_record_with_black_cameras.py`

2. **修改部署脚本**：
   - 将 `deploy_pi05_with_camera.py` 中的包装脚本改回直接调用 `lerobot-record`

3. **恢复摄像头配置**：
   - 如果需要，可以配置三个物理摄像头

**不需要恢复任何源码修改**，因为我们从未修改过源码！

## 优点

- ✅ **完全不修改源码**：所有修改都在 `my_scripts/` 目录下
- ✅ **易于恢复**：删除文件即可完全移除
- ✅ **不影响其他功能**：只在需要时加载
- ✅ **符合 LeRobot 架构**：使用观察处理器，这是官方推荐的方式

## 技术细节

### 观察处理器

观察处理器是 LeRobot 的官方扩展机制，用于处理观察数据：
- 继承自 `ObservationProcessorStep`
- 注册到 `ProcessorStepRegistry`
- 在观察处理管道中自动调用

### 猴子补丁

使用 Python 的猴子补丁（monkey patching）在运行时替换函数：
- 不修改源码文件
- 只在运行时生效
- 可以随时移除

### 包装函数

通过包装默认函数来扩展功能：
- 调用原始函数
- 添加自定义逻辑
- 保持接口兼容
