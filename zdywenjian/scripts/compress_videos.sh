#!/bin/bash

# 视频压缩脚本
# 压缩指定文件夹中的所有视频文件

SOURCE_DIR="/home/leaprobotics002/Desktop/SHIPIN"
OUTPUT_DIR="${SOURCE_DIR}_compressed"

# 创建输出文件夹
mkdir -p "$OUTPUT_DIR"

# 压缩参数设置
# -crf 28: 质量参数，28是较好的压缩比（范围0-51，数值越大压缩越多）
# -preset medium: 编码速度与压缩比的平衡
# -c:v libx264: 使用H.264编码器
# -c:a aac: 音频编码为AAC
# -b:a 128k: 音频码率128kbps

echo "开始压缩视频文件..."
echo "源文件夹: $SOURCE_DIR"
echo "输出文件夹: $OUTPUT_DIR"
echo ""

# 遍历所有视频文件
for video in "$SOURCE_DIR"/*.mp4; do
    if [ -f "$video" ]; then
        filename=$(basename "$video")
        output_file="$OUTPUT_DIR/$filename"
        
        echo "正在压缩: $filename"
        
        # 使用ffmpeg压缩视频
        ffmpeg -i "$video" \
            -c:v libx264 \
            -crf 28 \
            -preset medium \
            -c:a aac \
            -b:a 128k \
            -movflags +faststart \
            -y \
            "$output_file" 2>&1 | grep -E "(Duration|time=|error)" || true
        
        # 显示压缩前后文件大小
        original_size=$(du -h "$video" | cut -f1)
        compressed_size=$(du -h "$output_file" | cut -f1)
        echo "  原始大小: $original_size"
        echo "  压缩后大小: $compressed_size"
        echo ""
    fi
done

echo "所有视频压缩完成！"
echo "压缩后的视频保存在: $OUTPUT_DIR"
