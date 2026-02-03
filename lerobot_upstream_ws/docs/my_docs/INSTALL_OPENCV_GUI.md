# 安装 OpenCV GUI 支持

## 问题
当前安装的是 `opencv-python-headless`，没有 GUI 支持，无法使用 `cv2.imshow()` 显示摄像头画面。

## 解决方案

### 方法 1: 安装带 GUI 的 OpenCV（推荐）

```bash
cd lerobot
source venv/bin/activate

# 卸载 headless 版本
pip uninstall -y opencv-python-headless

# 安装带 GUI 的版本
pip install opencv-python
```

### 方法 2: 如果方法 1 不行，安装系统依赖后重装

```bash
# 安装系统依赖
sudo apt update
sudo apt install -y libgtk2.0-dev pkg-config

# 然后重新安装 opencv-python
cd lerobot
source venv/bin/activate
pip uninstall -y opencv-python-headless
pip install opencv-python
```

### 方法 3: 如果仍然不行，使用保存图片模式

脚本已经更新，即使没有 GUI 支持，也会自动保存图片到当前目录。

## 验证安装

```bash
cd lerobot
source venv/bin/activate

# 测试 GUI 支持
python -c "import cv2; w = cv2.namedWindow('test', cv2.WINDOW_NORMAL); cv2.destroyWindow('test'); print('✓ GUI 支持正常')"
```

## 使用摄像头脚本

```bash
# 显示摄像头画面（如果有 GUI 支持）
python my_scripts/show_camera.py --camera 0

# 如果没有 GUI，脚本会自动保存图片
```
