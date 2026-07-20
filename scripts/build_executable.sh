#!/bin/bash
# DogAgent 独立可执行文件构建脚本
# 将狗狗端打包为单个可执行文件，无需任何依赖

set -e

echo "=========================================="
echo "  DogAgent 独立可执行文件构建脚本"
echo "=========================================="
echo ""

# 检查 PyInstaller
if ! command -v pyinstaller &> /dev/null; then
    echo "正在安装 PyInstaller..."
    pip install pyinstaller
fi

# 检测操作系统
OS="$(uname -s)"
case "${OS}" in
    Linux*)     PLATFORM="linux";;
    Darwin*)    PLATFORM="macos";;
    CYGWIN*|MINGW*|MSYS*) PLATFORM="windows";;
    *)          PLATFORM="unknown";;
esac

echo "检测到平台: ${PLATFORM}"
echo ""

# 构建目录
BUILD_DIR="build/executable"
DIST_DIR="dist"

# 清理旧文件
rm -rf ${BUILD_DIR} ${DIST_DIR}

# 创建构建目录
mkdir -p ${BUILD_DIR}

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
if [ "${PLATFORM}" = "windows" ]; then
    EXECUTABLE="dist/dogagent-dog.exe"
else
    EXECUTABLE="dist/dogagent-dog"
fi

if [ -f "${EXECUTABLE}" ]; then
    echo ""
    echo "=========================================="
    echo "  构建成功！"
    echo "=========================================="
    echo ""
    echo "  可执行文件: ${EXECUTABLE}"
    echo "  文件大小: $(du -h ${EXECUTABLE} | cut -f1)"
    echo ""
    echo "  使用方法:"
    echo "    ${EXECUTABLE}"
    echo ""
    echo "  命令行选项:"
    echo "    -m, --mode MODE     连接模式 (lan/cloud/auto)"
    echo "    --relay-host HOST   中继服务器地址"
    echo "    --relay-port PORT   中继服务器端口"
    echo "    -c, --config FILE   配置文件路径"
    echo "    -b, --bind          强制重新绑定"
    echo ""

    # 复制到构建目录
    cp ${EXECUTABLE} ${BUILD_DIR}/
    echo "  已复制到: ${BUILD_DIR}/"
    echo ""
else
    echo "构建失败！"
    exit 1
fi
