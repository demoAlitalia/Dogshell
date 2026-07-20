@echo off
REM DogAgent 独立可执行文件构建脚本 (Windows)
REM 将狗狗端打包为单个可执行文件，无需任何依赖

echo ==========================================
echo   DogAgent 独立可执行文件构建脚本
echo ==========================================
echo.

REM 检查 PyInstaller
where pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo 正在安装 PyInstaller...
    pip install pyinstaller
)

echo 检测到平台: Windows
echo.

REM 构建目录
set BUILD_DIR=build\executable
set DIST_DIR=dist

REM 清理旧文件
if exist %BUILD_DIR% rmdir /s /q %BUILD_DIR%
if exist %DIST_DIR% rmdir /s /q %DIST_DIR%

REM 创建构建目录
mkdir %BUILD_DIR%

echo 开始构建狗狗端独立可执行文件...
echo.

REM 使用 PyInstaller 打包
cd dog

pyinstaller ^
    --onefile ^
    --name dogagent-dog ^
    --clean ^
    --noconfirm ^
    --strip ^
    --exclude-module tkinter ^
    --exclude-module matplotlib ^
    --exclude-module numpy ^
    --exclude-module pandas ^
    --exclude-module scipy ^
    --exclude-module PIL ^
    --exclude-module rich ^
    --exclude-module websockets ^
    --exclude-module asyncio ^
    --exclude-module unittest ^
    --exclude-module test ^
    dog_standalone.py

cd ..

REM 检查构建结果
set EXECUTABLE=dist\dogagent-dog.exe

if exist %EXECUTABLE% (
    echo.
    echo ==========================================
    echo   构建成功！
    echo ==========================================
    echo.
    echo   可执行文件: %EXECUTABLE%

    REM 获取文件大小
    for %%A in (%EXECUTABLE%) do echo   文件大小: %%~zA 字节

    echo.
    echo   使用方法:
    echo     %EXECUTABLE%
    echo.
    echo   命令行选项:
    echo     -m, --mode MODE     连接模式 (lan/cloud/auto)
    echo     --relay-host HOST   中继服务器地址
    echo     --relay-port PORT   中继服务器端口
    echo     -c, --config FILE   配置文件路径
    echo     -b, --bind          强制重新绑定
    echo.

    REM 复制到构建目录
    copy %EXECUTABLE% %BUILD_DIR%\
    echo   已复制到: %BUILD_DIR%\
    echo.
) else (
    echo 构建失败！
    exit /b 1
)

pause
