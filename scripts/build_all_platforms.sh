#!/bin/bash
# DogAgent 跨平台构建脚本
# 使用 Docker 构建 Linux/macOS/Windows 版本

set -e

echo "=========================================="
echo "  DogAgent 跨平台构建脚本"
echo "=========================================="
echo ""

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "错误: 需要安装 Docker"
    echo "请访问: https://docs.docker.com/get-docker/"
    exit 1
fi

# 构建目录
BUILD_DIR="build/cross-platform"
DIST_DIR="dist"

# 清理旧文件
rm -rf ${BUILD_DIR}
mkdir -p ${BUILD_DIR}

echo "开始跨平台构建..."
echo ""

# Linux 构建
echo "【构建 Linux 版本】"
docker run --rm -v "$(pwd):/app" -w /app python:3.10-slim bash -c "
    pip install pyinstaller &&
    cd dog &&
    pyinstaller --onefile --name dogagent-dog-linux --clean --noconfirm dog_standalone.py &&
    cp dist/dogagent-dog-linux ../${BUILD_DIR}/
"
echo "  ✓ Linux 版本构建完成"

# macOS 构建 (需要 macOS 环境)
echo ""
echo "【macOS 版本】"
echo "  ⚠ macOS 版本需要在 macOS 环境中构建"
echo "  请在 macOS 上运行: ./scripts/build_executable.sh"

# Windows 构建 (需要 Windows 环境)
echo ""
echo "【Windows 版本】"
echo "  ⚠ Windows 版本需要在 Windows 环境中构建"
echo "  请在 Windows 上运行: scripts\\build_executable.bat"

echo ""
echo "=========================================="
echo "  构建完成！"
echo "=========================================="
echo ""
echo "  生成的可执行文件:"
echo "    ${BUILD_DIR}/dogagent-dog-linux"
echo ""
echo "  注意: macOS 和 Windows 版本需要在对应平台构建"
echo ""
