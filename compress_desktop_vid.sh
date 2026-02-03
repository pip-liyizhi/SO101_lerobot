#!/bin/bash

# 压缩 Desktop 上 "VID_20260203_180528.mp4等2个文件" 文件夹内的视频
SOURCE_DIR="/home/leaprobotics002/Desktop/VID_20260203_180528.mp4等2个文件"
OUTPUT_DIR="/home/leaprobotics002/Desktop/VID_20260203_180528.mp4等2个文件_compressed"

mkdir -p "$OUTPUT_DIR"

echo "开始压缩视频..."
echo "源: $SOURCE_DIR"
echo "输出: $OUTPUT_DIR"
echo ""

for video in "$SOURCE_DIR"/*.mp4; do
    if [ -f "$video" ]; then
        name=$(basename "$video")
        out="$OUTPUT_DIR/$name"
        echo "压缩: $name"
        ffmpeg -i "$video" -c:v libx264 -crf 28 -preset medium -c:a aac -b:a 128k -movflags +faststart -y "$out" 2>&1 | grep -E "(Duration|time=|error)" || true
        echo "  原始: $(du -h "$video" | cut -f1) → 压缩后: $(du -h "$out" | cut -f1)"
        echo ""
    fi
done

echo "完成。压缩视频在: $OUTPUT_DIR"
