# 摄像头连接失败问题分析

## 问题描述

在执行 `deploy_pi05_with_camera.py` 时，出现以下错误：

```
RuntimeError: OpenCVCamera(0) failed to set capture_width=640 (actual_width=0, width_success=False).
```

## 根本原因

1. **配置了三个摄像头**：`base_0_rgb`, `left_wrist_0_rgb`, `right_wrist_0_rgb`
2. **都使用同一个物理摄像头**：索引 0
3. **OpenCV 限制**：同一个物理摄像头不能被多个 `VideoCapture` 对象同时打开
4. **第一个摄像头连接成功**，但第二个或第三个连接时失败

## 错误流程

1. `base_0_rgb` 连接成功：`OpenCVCamera(0) connected.`
2. OpenCV 尝试使用 obsensor 后端但失败（警告信息）
3. `left_wrist_0_rgb` 或 `right_wrist_0_rgb` 尝试连接时失败
4. 无法设置分辨率：`actual_width=0, width_success=False`

## 解决方案

### 方案 1：修改 LeRobot 代码支持摄像头共享（推荐但复杂）

需要修改 `lerobot/cameras/opencv/camera_opencv.py`，让多个逻辑摄像头共享同一个 `VideoCapture` 对象。

### 方案 2：使用 rename_map（需要确认是否支持）

只配置一个物理摄像头，使用 `rename_map` 在观察处理层面复制图像到三个键名。

### 方案 3：使用多个物理摄像头（如果有）

如果有多个物理摄像头，分别配置不同的索引。

### 方案 4：修改 Pi0.5 模型输入（不推荐）

修改模型，使其只接受一个摄像头输入。这需要重新训练模型。

## 当前状态

- 单独测试时，摄像头 0 可以正常设置 640x480
- 问题出现在多个摄像头对象同时打开同一个设备时
- 需要修改代码或使用其他方案来解决

## 下一步

1. 检查 LeRobot 是否已经支持摄像头共享（查看代码）
2. 如果不支持，实现方案 1 或方案 2
3. 或者使用方案 3（如果有多个物理摄像头）
