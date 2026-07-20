#!/bin/bash
# DogAgent Linux 构建脚本
# 在 Linux 系统上运行此脚本构建独立可执行文件

set -e

echo "=========================================="
echo "  DogAgent Linux 构建脚本"
echo "=========================================="
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "错误: 需要安装 Python 3"
    echo "请运行: sudo apt-get install python3 python3-pip"
    exit 1
fi

# 检查 PyInstaller
if ! command -v pyinstaller &> /dev/null; then
    echo "正在安装 PyInstaller..."
    pip3 install pyinstaller
fi

echo "检测到平台: Linux"
echo "Python 版本: $(python3 --version)"
echo ""

# 进入项目目录
cd "$(dirname "$0")/.."

# 清理旧文件
rm -rf build/executable/linux
mkdir -p build/executable/linux

echo "开始构建狗狗端独立可执行文件..."
echo ""

# 使用 PyInstaller 打包
cd dog

pyinstaller \
    --onefile \
    --name dogagent-dog \
    --clean \
    --noconfirm \
    --strip \
    --exclude-module tkinter \
    --exclude-module matplotlib \
    --exclude-module numpy \
    --exclude-module pandas \
    --exclude-module scipy \
    --exclude-module PIL \
    --exclude-module rich \
    --exclude-module websockets \
    --exclude-module asyncio \
    --exclude-module unittest \
    --exclude-module test \
    dog_standalone.py

cd ..

# 检查构建结果
EXECUTABLE="dist/dogagent-dog"

if [ -f "${EXECUTABLE}" ]; then
    # 复制到构建目录
    cp ${EXECUTABLE} build/executable/linux/
    chmod +x build/executable/linux/dogagent-dog

    echo ""
    echo "=========================================="
    echo "  构建成功！"
    echo "=========================================="
    echo ""
    echo "  可执行文件: build/executable/linux/dogagent-dog"
    echo "  文件大小: $(du -h build/executable/linux/dogagent-dog | cut -f1)"
    echo ""
    echo "  使用方法:"
    echo "    ./build/executable/linux/dogagent-dog"
    echo ""
    echo "  分发说明:"
    echo "    将 dogagent-dog 文件复制到目标 Linux 机器即可运行"
    echo "    无需安装 Python 或任何依赖"
    echo ""
else
    echo "构建失败！"
    exit 1
fi
