@echo off
REM DogAgent Build Script for Windows (MinGW)
REM This script compiles without CMake

echo === DogAgent Build (MinGW) ===
echo.

REM Check for GCC
where gcc >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: GCC not found. Install MinGW-w64
    exit /b 1
)

REM Check for libsodium
echo Checking for libsodium...
if not exist "C:\libsodium" (
    echo Warning: libsodium not found at C:\libsodium
    echo Please download from: https://download.libsodium.org/libsodium/releases/
    echo Extract to C:\libsodium
    echo.
    echo Or install via vcpkg: vcpkg install libsodium
    pause
    exit /b 1
)

REM Create build directory
if not exist build mkdir build

echo Compiling C core library...

REM Compile source files
gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\protocol.c -o build\protocol.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\crypto.c -o build\crypto.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\binding.c -o build\binding.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\lan_discover.c -o build\lan_discover.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\tcp_conn.c -o build\tcp_conn.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\p2p.c -o build\p2p.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\relay.c -o build\relay.o

gcc -c -Wall -Wextra -O2 ^
    -I include ^
    -I C:\libsodium\include ^
    src\dogagent_core.c -o build\dogagent_core.o

REM Link shared library
echo Linking...
gcc -shared -o build\dogagent.dll ^
    build\protocol.o ^
    build\crypto.o ^
    build\binding.o ^
    build\lan_discover.o ^
    build\tcp_conn.o ^
    build\p2p.o ^
    build\relay.o ^
    build\dogagent_core.o ^
    -LC:\libsodium\lib -lsodium ^
    -lws2_32 -liphlpapi

if %errorlevel% equ 0 (
    echo.
    echo === Build Successful! ===
    echo Output: build\dogagent.dll
    echo.
) else (
    echo.
    echo === Build Failed! ===
    echo.
)

pause
