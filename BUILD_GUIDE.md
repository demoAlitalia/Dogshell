# DogAgent 跨平台构建指南

## 构建方法

有三种方法可以构建跨平台可执行文件：

1. **本地构建**: 在每个平台上运行构建脚本
2. **Docker 构建**: 使用 Docker 容器构建 Linux 版本
3. **GitHub Actions**: 自动化 CI/CD 构建

---

## 方法1: 本地构建

### Windows 构建

```cmd
# 1. 安装 Python 3.8+
# 下载: https://www.python.org/downloads/

# 2. 安装 PyInstaller
pip install pyinstaller

# 3. 运行构建脚本
scripts\build_executable.bat

# 4. 输出文件
build\executable\dogagent-dog.exe
```

### Linux 构建

```bash
# 1. 安装依赖
sudo apt-get update
sudo apt-get install python3 python3-pip

# 2. 安装 PyInstaller
pip3 install pyinstaller

# 3. 运行构建脚本
chmod +x scripts/build_linux.sh
./scripts/build_linux.sh

# 4. 输出文件
build/executable/linux/dogagent-dog
```

### macOS 构建

```bash
# 1. 安装依赖
brew install python3

# 2. 安装 PyInstaller
pip3 install pyinstaller

# 3. 运行构建脚本
chmod +x scripts/build_macos.sh
./scripts/build_macos.sh

# 4. 输出文件
build/executable/macos/dogagent-dog
```

---

## 方法2: Docker 构建

### 安装 Docker

- **Windows**: https://docs.docker.com/desktop/install/windows-install/
- **macOS**: https://docs.docker.com/desktop/install/mac-install/
- **Linux**: https://docs.docker.com/engine/install/

### 构建 Linux 版本

```bash
# 使用 Docker 构建 Linux 版本
docker run --rm -v "$(pwd):/app" -w /app python:3.11-slim bash -c "
    pip install pyinstaller &&
    cd dog &&
    pyinstaller --onefile --name dogagent-dog --clean --noconfirm dog_standalone.py &&
    cp dist/dogagent-dog ../build/executable/linux/
"
```

### 使用 Docker Compose

```bash
# 创建 docker-compose.yml 后运行
docker-compose up --build
```

---

## 方法3: GitHub Actions (推荐)

### 设置步骤

1. **Fork 或克隆项目到 GitHub**

2. **启用 GitHub Actions**
   - 进入仓库 Settings -> Actions -> General
   - 选择 "Allow all actions"

3. **推送代码触发构建**
   ```bash
   git add .
   git commit -m "Add build workflow"
   git push origin main
   ```

4. **查看构建结果**
   - 进入 Actions 页面
   - 点击最新的工作流运行
   - 下载 Artifacts

5. **创建发布版本**
   - 推送到 main 分支会自动创建 Release
   - 在 Releases 页面下载可执行文件

### 工作流说明

```yaml
# .github/workflows/build.yml
- 触发条件: push/PR 到 main 分支
- 构建平台: Linux, macOS, Windows
- Python 版本: 3.11
- 输出: 独立可执行文件
```

---

## 构建产物

构建完成后，会生成以下文件：

```
build/executable/
├── linux/
│   └── dogagent-dog          # Linux 可执行文件
├── macos/
│   └── dogagent-dog          # macOS 可执行文件
└── windows/
    └── dogagent-dog.exe      # Windows 可执行文件
```

### 文件大小

| 平台 | 文件大小 |
|------|---------|
| Linux | ~8 MB |
| macOS | ~9 MB |
| Windows | ~8 MB |

---

## 使用方法

### 直接运行

```bash
# Linux
./dogagent-dog

# macOS
./dogagent-dog

# Windows
dogagent-dog.exe
```

### 命令行选项

```bash
# 显示帮助
./dogagent-dog --help

# 指定连接模式
./dogagent-dog --mode cloud --relay-host your-server.com

# 指定配置文件
./dogagent-dog --config /path/to/config.json

# 强制重新绑定
./dogagent-dog --bind
```

### 分发说明

1. **无需依赖**: 可执行文件包含所有必要组件
2. **单文件分发**: 只需分发一个文件
3. **跨平台**: 每个平台有对应的可执行文件
4. **即插即用**: 复制到目标机器即可运行

---

## 故障排除

### Linux 权限问题

```bash
chmod +x dogagent-dog
```

### macOS 安全限制

```bash
# 移除隔离属性
xattr -d com.apple.quarantine dogagent-dog

# 或者在系统偏好设置中允许
# 系统偏好设置 -> 安全性与隐私 -> 通用 -> 允许从以下位置下载的应用
```

### Windows SmartScreen

1. 右键点击可执行文件
2. 选择"属性"
3. 点击"解除锁定"
4. 点击"确定"

### 构建失败

```bash
# 清理缓存
rm -rf build/ dist/ *.spec

# 重新构建
pyinstaller --onefile --name dogagent-dog dog_standalone.py
```

---

## 高级配置

### 自定义图标

```bash
pyinstaller --onefile --icon=icon.ico --name dogagent-dog dog_standalone.py
```

### 减小文件大小

```bash
# 使用 UPX 压缩
# 1. 安装 UPX: https://github.com/upx/upx/releases
# 2. 构建时添加 --upx-dir 参数
pyinstaller --onefile --upx-dir=/path/to/upx dog_standalone.py
```

### 添加版本信息

```bash
# 创建 version.txt
# 在 PyInstaller 中使用 --version-file 参数
pyinstaller --onefile --version-file=version.txt dog_standalone.py
```

---

## CI/CD 集成

### GitHub Actions

参见 `.github/workflows/build.yml`

### GitLab CI

```yaml
build:
  image: python:3.11
  script:
    - pip install pyinstaller
    - cd dog
    - pyinstaller --onefile --name dogagent-dog dog_standalone.py
  artifacts:
    paths:
      - dog/dist/dogagent-dog
```

### Jenkins

```groovy
pipeline {
    agent any
    stages {
        stage('Build') {
            steps {
                sh 'pip install pyinstaller'
                sh 'cd dog && pyinstaller --onefile --name dogagent-dog dog_standalone.py'
            }
        }
    }
    post {
        success {
            archiveArtifacts 'dog/dist/dogagent-dog'
        }
    }
}
```

---

## 最佳实践

1. **版本控制**: 每次构建都打标签
2. **测试验证**: 构建后在目标平台测试
3. **文档更新**: 更新版本说明和使用文档
4. **安全扫描**: 使用安全工具扫描可执行文件
5. **签名**: 对发布的可执行文件进行签名

---

## 联系支持

如有问题，请提交 Issue 或联系开发者。
