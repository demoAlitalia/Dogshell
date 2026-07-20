#!/bin/bash
# DogAgent Build Script for Linux/macOS

set -e

echo "🐕 Building DogAgent Core..."

# Check dependencies
command -v cmake >/dev/null 2>&1 || { echo "Error: cmake is required"; exit 1; }
command -v gcc >/dev/null 2>&1 || command -v clang >/dev/null 2>&1 || { echo "Error: C compiler is required"; exit 1; }

# Check for libsodium
if ! pkg-config --exists libsodium 2>/dev/null; then
    echo "Installing libsodium..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install libsodium
    elif command -v apt-get >/dev/null 2>&1; then
        sudo apt-get install -y libsodium-dev
    elif command -v yum >/dev/null 2>&1; then
        sudo yum install -y libsodium-devel
    else
        echo "Please install libsodium manually"
        exit 1
    fi
fi

# Create build directory
mkdir -p build
cd build

# Configure
cmake ../core -DCMAKE_BUILD_TYPE=Release

# Build
cmake --build . -j$(nproc 2>/dev/null || echo 4)

echo "✅ Build complete!"
echo "Library: $(pwd)/libdogagent.so"

# Install (optional)
if [ "$1" = "--install" ]; then
    echo "Installing..."
    sudo cmake --install .
    echo "✅ Installed to /usr/local"
fi
