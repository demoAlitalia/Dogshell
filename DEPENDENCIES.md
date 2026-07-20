# DogAgent 依赖说明

## 依赖对比

| 依赖项 | 主人端 | 狗狗端 | 说明 |
|--------|--------|--------|------|
| **Python 3.8+** | ✅ 必需 | ✅ 必需 | 运行环境 |
| **socket** | ✅ | ✅ | 标准库 - 网络通信 |
| **hashlib** | ✅ | ✅ | 标准库 - 加密哈希 |
| **hmac** | ✅ | ✅ | 标准库 - 消息认证 |
| **secrets** | ✅ | ✅ | 标准库 - 安全随机数 |
| **json** | ✅ | ✅ | 标准库 - 数据序列化 |
| **threading** | ✅ | ✅ | 标准库 - 多线程 |
| **http.client** | ✅ | ✅ | 标准库 - HTTP 客户端 |
| **subprocess** | ✅ | ✅ | 标准库 - 命令执行 |
| **rich** | ⚠️ 可选 | ❌ 不需要 | TUI 界面美化 |
| **websockets** | ⚠️ 可选 | ❌ 不需要 | WebSocket 通信 |

## 设计理念

### 主人端 (Master)
- **完整功能**: 支持所有通信模式
- **美观界面**: 使用 rich 库提供 TUI
- **灵活通信**: 支持 WebSocket 和 HTTP

### 狗狗端 (Dog)
- **零依赖**: 仅使用 Python 标准库
- **轻量级**: 可打包为单个可执行文件
- **自适应**: 自动选择最佳通信方式
- **自主运行**: 无需主人干预配置

## 安装指南

### 主人端安装

```bash
# 基础安装（无外部依赖）
cd master

# 完整安装（包含美化界面）
pip install -r requirements.txt
```

### 狗狗端安装

```bash
# 无需安装！直接运行
cd dog
python dog.py

# 或打包为可执行文件
pip install pyinstaller
pyinstaller --onefile dog.py
```

## 通信模式对比

| 模式 | 主人端 | 狗狗端 | 依赖 |
|------|--------|--------|------|
| **LAN 直连** | ✅ | ✅ | 无外部依赖 |
| **HTTP 中继** | ✅ | ✅ | 无外部依赖 |
| **WebSocket 中继** | ✅ | ❌ | 需要 websockets |

## 打包为可执行文件

### 狗狗端打包（推荐）

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包为单文件
cd dog
pyinstaller --onefile --name dogagent-dog dog.py

# 生成文件: dist/dogagent-dog.exe (Windows) 或 dist/dogagent-dog (Linux/macOS)
```

### 主人端打包

```bash
# 安装依赖
pip install -r requirements.txt

# 打包
cd master
pyinstaller --onefile --name dogagent-master master.py
```

## 运行环境

### 最小运行环境
- Python 3.8+
- 无外部依赖

### 推荐运行环境
- Python 3.10+
- rich (主人端美化界面)
- websockets (WebSocket 通信)

## 资源占用

| 指标 | 狗狗端 | 主人端 |
|------|--------|--------|
| **内存占用** | ~10 MB | ~20 MB |
| **磁盘空间** | ~5 MB | ~10 MB |
| **启动时间** | <1 秒 | <2 秒 |
| **CPU 占用** | <1% | <2% |

## 适配复杂环境

狗狗端设计为适配各种复杂环境：

1. **无网络环境**: 支持局域网直连
2. **受限网络**: 支持 HTTP 长轮询
3. **无管理员权限**: 无需安装系统依赖
4. **嵌入式设备**: 轻量级，资源占用少
5. **离线运行**: 可预装后离线使用

## 故障排除

### 狗狗端无法连接

```bash
# 检查网络
ping 主人端IP

# 检查端口
telnet 中继服务器 8765

# 使用 HTTP 模式
python dog.py --mode cloud --relay http://服务器:8765
```

### 主人端界面异常

```bash
# 安装 rich
pip install rich

# 或使用简化模式
python master.py --no-rich
```
