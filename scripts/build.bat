@echo off
REM DogAgent Build Script for Windows

echo Building DogAgent Core...

REM Check for cmake
where cmake >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: cmake is required. Install from https://cmake.org/
    exit /b 1
)

REM Check for Visual Studio or MinGW
where cl >nul 2>&1
if %errorlevel% neq 0 (
    where gcc >nul 2>&1
    if %errorlevel% neq 0 (
        echo Error: C compiler required (Visual Studio or MinGW)
        exit /b 1
    )
)

REM Create build directory
if not exist build mkdir build
cd build

REM Configure
cmake ../core -DCMAKE_BUILD_TYPE=Release

REM Build
cmake --build . --config Release

echo Build complete!
echo Library: %cd%\Release\dogagent.dll

REM Note: libsodium needs to be installed manually on Windows
REM Download from: https://download.libsodium.org/libsodium/releases/
