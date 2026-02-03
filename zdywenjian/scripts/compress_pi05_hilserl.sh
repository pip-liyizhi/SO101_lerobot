#!/bin/bash

# 视频压缩脚本 - pi0.5,hilserl视频 文件夹
SOURCE_DIR="/home/leaprobotics002/Desktop/pi0.5,hilserl视频"
OUTPUT_DIR="/home/leaprobotics002/Desktop/pi0.5,hilserl视频_compressed"

mkdir -p "$OUTPUT_DIR"

echo "开始压缩视频文件..."
echo "源文件夹: $SOURCE_DIR"
echo "输出文件夹: $OUTPUT_DIR"
echo ""

for video in "$SOURCE_DIR"/*.mp4; do
    if [ -f "$video" ]; then
        filename=$(basename "$video")
        output_file="$OUTPUT_DIR/$filename"
        echo "正在压缩: $filename"
        ffmpeg -i "$video" \
            -c:v libx264 \
            -crf 28 \
            -preset medium \
            -c:a aac \
            -b:a 128k \
            -movflags +faststart \
            -y \
            "$output_file" 2>&1 | grep -E "(Duration|time=|error)" || true
        original_size=$(du -h "$video" | cut -f1)
        compressed_size=$(du -h "$output_file" | cut -f1)
        echo "  原始: $original_size → 压缩后: $compressed_size"
        echo ""
    fi
done

echo "所有视频压缩完成！"
echo "压缩后的视频保存在: $OUTPUT_DIR"
