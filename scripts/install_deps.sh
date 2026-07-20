#!/bin/bash
# DogAgent Dependency Installer

set -e

echo "=== DogAgent Dependency Installer ==="
echo ""

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     MACHINE=Linux;;
    Darwin*)    MACHINE=Mac;;
    CYGWIN*)    MACHINE=Cygwin;;
    MINGW*)     MACHINE=MinGw;;
    *)          MACHINE="UNKNOWN:${OS}"
esac

echo "Detected OS: ${MACHINE}"
echo ""

# Install libsodium
install_libsodium() {
    echo "Installing libsodium..."
    case "${MACHINE}" in
        Linux)
            if command -v apt-get &> /dev/null; then
                sudo apt-get update
                sudo apt-get install -y libsodium-dev
            elif command -v yum &> /dev/null; then
                sudo yum install -y libsodium-devel
            elif command -v dnf &> /dev/null; then
                sudo dnf install -y libsodium-devel
            elif command -v pacman &> /dev/null; then
                sudo pacman -S libsodium
            else
                echo "Unsupported Linux distribution"
                echo "Please install libsodium manually: https://doc.libsodium.org/"
                exit 1
            fi
            ;;
        Mac)
            if command -v brew &> /dev/null; then
                brew install libsodium
            else
                echo "Homebrew not found. Installing..."
                /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
                brew install libsodium
            fi
            ;;
        *)
            echo "Please install libsodium manually for your platform"
            echo "Download: https://download.libsodium.org/libsodium/releases/"
            exit 1
            ;;
    esac
    echo "✓ libsodium installed"
}

# Install cmake
install_cmake() {
    if command -v cmake &> /dev/null; then
        echo "✓ cmake already installed"
        return
    fi

    echo "Installing cmake..."
    case "${MACHINE}" in
        Linux)
            sudo apt-get install -y cmake || sudo yum install -y cmake
            ;;
        Mac)
            brew install cmake
            ;;
        *)
            echo "Please install cmake manually: https://cmake.org/"
            exit 1
            ;;
    esac
    echo "✓ cmake installed"
}

# Install Python 3
install_python() {
    if command -v python3 &> /dev/null; then
        echo "✓ Python 3 already installed"
        return
    fi

    echo "Installing Python 3..."
    case "${MACHINE}" in
        Linux)
            sudo apt-get install -y python3 python3-pip
            ;;
        Mac)
            brew install python3
            ;;
        *)
            echo "Please install Python 3 manually: https://www.python.org/"
            exit 1
            ;;
    esac
    echo "✓ Python 3 installed"
}

# Install GCC or Clang
install_compiler() {
    if command -v gcc &> /dev/null; then
        echo "✓ GCC already installed"
        return
    elif command -v clang &> /dev/null; then
        echo "✓ Clang already installed"
        return
    fi

    echo "Installing C compiler..."
    case "${MACHINE}" in
        Linux)
            sudo apt-get install -y build-essential
            ;;
        Mac)
            xcode-select --install
            ;;
        *)
            echo "Please install a C compiler"
            exit 1
            ;;
    esac
    echo "✓ C compiler installed"
}

# Main
echo "Step 1: Install C compiler"
install_compiler
echo ""

echo "Step 2: Install cmake"
install_cmake
echo ""

echo "Step 3: Install libsodium"
install_libsodium
echo ""

echo "Step 4: Install Python 3"
install_python
echo ""

echo "=== All dependencies installed! ==="
echo ""
echo "Next steps:"
echo "  1. Build C core: ./scripts/build.sh"
echo "  2. Run master:   python3 master/master.py"
echo "  3. Run dog:      python3 dog/dog.py"
