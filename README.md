# DogAgent - 忠诚伙伴 AI 自动化系统

<p align="center">
  🐕 基于"狗狗是人类忠诚伙伴"理念设计的 AI Agent 自动化系统
</p>

## 简介

DogAgent 是一款跨平台 AI Agent 自动化系统，将软件程序设计为忠诚的"狗狗"伙伴。主人端下发指令，狗狗端自主寻主并执行任务。

### 核心特性

- **跨平台支持**: Linux / macOS / Windows 全平台兼容
- **独立可执行**: 狗狗端可打包为单个可执行文件，零依赖运行
- **认主仪式**: 首次运行自动绑定主人和狗狗
- **混合执行**: 简单指令直接执行，复杂任务 AI 自主决策
- **端到端加密**: 所有通信内容 ChaCha20-Poly1305 加密
- **三模式通信**: 局域网直连 / 云端中继 / P2P 打洞
- **自动寻主**: 断线后自动进入寻主模式

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        主人端 (Master)                          │
│  ┌───────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ TUI 界面  │→ │ 命令构建  │→ │ 加密模块  │→ │  远程连接器  │  │
│  │  (rich)   │  │ Command  │  │  Crypto  │  │  Connector   │  │
│  └───────────┘  └──────────┘  └──────────┘  └──────┬───────┘  │
│                                                     │          │
├─────────────────────────────────────────────────────┤──────────┤
│                     通信层 (C/Python)                │          │
│  ┌──────────┐  ┌──────────────┐  ┌────────────────┐│          │
│  │ LAN UDP  │  │ Cloud Relay  │  │   P2P/STUN     ││          │
│  │ 广播发现  │  │  HTTP/WS    │  │   NAT 穿透     ││          │
│  └──────────┘  └──────────────┘  └────────────────┘│          │
├─────────────────────────────────────────────────────┴──────────┤
│                                                                 │
├─────────────────────────────────────────────────────────────────┤
│                        狗狗端 (Dog)                             │
│  ┌───────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │ 连接管理  │→ │ 指令解析  │→ │ 加密模块  │→ │  核心引擎   │  │
│  │Connector │  │  Parser  │  │  Crypto  │  │    Core     │  │
│  └───────────┘  └──────────┘  └──────────┘  └──────┬───────┘  │
│                                                     │          │
│  ┌───────────┐  ┌──────────┐  ┌──────────────────────┴───────┐ │
│  │ 任务执行  │  │ 自主决策  │  │         寻主模块             │ │
│  │ Executor │  │  Planner │  │       FindMaster            │ │
│  └───────────┘  └──────────┘  └──────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 快速开始

### 方式1: 使用独立可执行文件 (推荐)

无需安装任何依赖，直接下载运行：

```bash
# 下载对应平台的可执行文件
# Linux:   dogagent-dog
# macOS:   dogagent-dog
# Windows: dogagent-dog.exe

# 运行
./dogagent-dog                    # Linux/macOS
dogagent-dog.exe                  # Windows

# 指定模式
./dogagent-dog --mode cloud --relay-host your-server.com
```

### 方式2: 使用 Python 运行

```bash
# 安装依赖
pip install -r requirements.txt

# 运行狗狗端
python dog/dog.py

# 运行主人端
python master/master.py
```

### 方式3: 构建独立可执行文件

```bash
# 安装 PyInstaller
pip install pyinstaller

# Windows 构建
scripts\build_executable.bat

# Linux 构建
chmod +x scripts/build_linux.sh
./scripts/build_linux.sh

# macOS 构建
chmod +x scripts/build_macos.sh
./scripts/build_macos.sh
```

---

## 项目结构

```
dogagent/
├── core/                          # C 核心通信层
│   ├── include/                   # 头文件
│   │   ├── protocol.h             # WOOF 协议定义
│   │   ├── crypto.h               # 加密接口
│   │   ├── binding.h              # 绑定数据结构
│   │   ├── lan_discover.h         # UDP 广播发现
│   │   ├── tcp_conn.h             # TCP 长连接
│   │   ├── p2p.h                  # NAT 穿透/STUN
│   │   ├── relay.h                # 云端中继
│   │   └── dogagent.h             # 统一 API
│   ├── src/                       # 实现文件
│   └── CMakeLists.txt             # CMake 构建配置
│
├── master/                        # 主人端 Python
│   ├── master.py                  # 主入口
│   ├── ui.py                      # TUI 交互界面
│   ├── commands.py                # 命令构建
│   ├── config.py                  # 配置管理
│   ├── connector.py               # 本地连接器
│   ├── remote_connector.py        # 远程加密连接器
│   ├── crypto.py                  # 加密模块
│   └── requirements.txt           # 依赖列表
│
├── dog/                           # 狗狗端 Python
│   ├── dog.py                     # 主入口
│   ├── dog_standalone.py          # 独立版本 (零依赖)
│   ├── core.py                    # 核心执行引擎
│   ├── config.py                  # 配置管理
│   ├── connector.py               # 本地连接器
│   ├── remote_connector.py        # 远程加密连接器
│   ├── lightweight_connector.py   # 轻量级连接器
│   ├── find_master.py             # 寻主模块
│   ├── crypto.py                  # 加密模块
│   └── requirements.txt           # 依赖列表 (无外部依赖)
│
├── relay_server.py                # 中继服务器
│
├── scripts/                       # 构建脚本
│   ├── build.sh                   # Linux/macOS C 库构建
│   ├── build.bat                  # Windows C 库构建
│   ├── build_executable.bat       # Windows 可执行文件构建
│   ├── build_linux.sh             # Linux 可执行文件构建
│   ├── build_macos.sh             # macOS 可执行文件构建
│   └── install_deps.sh            # 依赖安装
│
├── .github/workflows/             # GitHub Actions
│   └── build.yml                  # 自动构建工作流
│
├── tests/                         # 测试文件
│   ├── test_protocol.c            # C 协议测试
│   ├── test_binding.py            # 绑定测试
│   ├── test_communication.py      # 通信测试
│   ├── test_windows.py            # Windows 集成测试
│   ├── test_startup.py            # 启动测试
│   ├── test_full_system.py        # 完整系统测试
│   ├── test_live.py               # 实际运行测试
│   ├── test_chinese_display.py    # 中文显示测试
│   ├── test_encryption.py         # 加密测试
│   ├── test_dialogue.py           # 对话测试
│   ├── test_remote.py             # 远程通信测试
│   └── test_remote_encrypted.py   # 远程加密测试
│
├── demo.py                        # 基础演示
├── demo_encrypted.py              # 加密通信演示
├── BUILD_GUIDE.md                 # 构建指南
├── DEPENDENCIES.md                # 依赖说明
└── README.md                      # 本文件
```

---

## 认主仪式

首次运行时，系统会自动触发认主仪式：

```
┌─────────────────────────────────────────────────────┐
│  主人端已启动，等待狗狗连接...                        │
│                                                     │
│  配对码: 58UDJO                                     │
│                                                     │
│  请在狗狗端输入此配对码完成绑定                       │
└─────────────────────────────────────────────────────┘

🐕 狗狗端发现主人广播，正在连接...
🐕 狗狗端已连接，验证配对码...
🐕 配对码验证成功！

╔═══════════════════════════════════════════════════════════════╗
║  🎉 认主成功！狗狗已经成为你忠诚的伙伴！                      ║
║                                                             ║
║  狗狗信息:                                                   ║
║  - ID: dog-uuid-1234                                        ║
║  - 平台: Windows                                            ║
║  - 状态: 忠诚守候中                                          ║
╚═══════════════════════════════════════════════════════════════╝
```

---

## 指令系统

### Level 1 - 简单指令 (直接响应)

| 指令 | 英文 | 说明 |
|------|------|------|
| 坐下 | sit | 坐下 |
| 叫一声 | bark | 叫一声 |
| 趴下 | down | 趴下 |
| 握手 | shake | 握手 |
| 转圈 | spin | 转圈 |
| 站起 | stand | 站起 |

### Level 2 - 工具指令 (调用系统工具)

| 指令 | 说明 | 示例 |
|------|------|------|
| 查看 | 查看文件内容 | `查看 ~/test.txt` |
| 运行 | 运行系统命令 | `运行 echo hello` |
| 执行 | 执行脚本 | `执行 python script.py` |
| 删除 | 删除文件 | `删除 ~/temp.txt` |
| 移动 | 移动文件 | `移动 src.txt dst.txt` |
| 复制 | 复制文件 | `复制 src.txt dst.txt` |

### Level 3 - 复合指令 (AI 拆解执行)

| 指令 | 说明 |
|------|------|
| 整理 | 整理文件系统 |
| 分析 | 分析数据 |
| 创建 | 创建内容 |
| 搜索 | 搜索内容 |

### Level 4 - 巡逻模式 (持续监控)

| 指令 | 说明 |
|------|------|
| 巡逻 | 进入/退出巡逻模式 |
| 监控 | 监控系统状态 |
| 守护 | 守护模式 |

---

## 通信模式

### 自动模式 (默认)

```
1. 尝试局域网直连 (LAN)
   ↓ 失败
2. 尝试 P2P 打洞 (NAT 穿透)
   ↓ 失败
3. 降级到云端中继 (Cloud Relay)
```

### 手动指定

```bash
# 强制 LAN 直连
./dogagent-dog --mode lan

# 强制云端中继
./dogagent-dog --mode cloud --relay-host your-server.com

# 自动模式 (默认)
./dogagent-dog --mode auto
```

---

## 安全特性

### 端到端加密

所有通信内容均使用 ChaCha20-Poly1305 加密，中继服务器无法解密消息内容。

### 密钥交换流程

```
主人端                              狗狗端
  │                                  │
  │ 1. 生成密钥对                     │ 1. 生成密钥对
  │    (secret_a, public_a)          │    (secret_b, public_b)
  │                                  │
  │ 2. 发送 public_a ──────────────>│ 2. 接收 public_a
  │                                  │
  │ 3. 接收 public_b <──────────────│ 3. 发送 public_b
  │                                  │
  │ 4. 派生共享密钥                  │ 4. 派生共享密钥
  │    shared = SHA256(              │    shared = SHA256(
  │      public_a XOR public_b)     │      public_a XOR public_b)
  │                                  │
  └──────────────────────────────────┘
           加密通道已建立
```

### 安全特性

- **密钥交换**: 双方公钥 XOR 组合派生共享密钥
- **消息加密**: ChaCha20-Poly1305 认证加密
- **篡改检测**: HMAC-SHA256 认证标签
- **随机 Nonce**: 每次加密使用随机 Nonce

---

## 使用示例

### 基础对话

```
dog master> 坐下
🐕 狗狗: 🐕 坐下了！汪！

dog master> 叫一声
🐕 狗狗: 🐕 汪汪汪！

dog master> 运行 echo 你好世界
🐕 狗狗: 你好世界

dog master> status
🐕 狗狗: {"platform": "Windows", "hostname": "lu0", "status": "忠诚守候中"}
```

### 加密通信

```
dog master> 坐下
   加密前: {"text": "坐下", "level": 1}
   加密后: e92e7367cf0f7d8f091550c33c4b0d77...
   加密长度: 58 字节
   解密后: 🐕 坐下了！汪！
```

---

## 命令行参数

### 狗狗端 (独立可执行文件)

```bash
dogagent-dog [options]

选项:
  -h, --help            显示帮助
  -c, --config FILE     指定配置文件
  -m, --mode MODE       连接模式 (lan/cloud/auto)
  --relay-host HOST     中继服务器地址
  --relay-port PORT     中继服务器端口
  -b, --bind            强制重新绑定
```

### 主人端

```bash
python master/master.py [options]

选项:
  -c, --config FILE    指定配置文件
  -b, --bind          强制重新绑定
  -m, --mode MODE     连接模式 (lan/cloud/p2p/auto)
  --relay URL         云端中继地址
```

### 中继服务器

```bash
python relay_server.py [options]

选项:
  -H, --host HOST    监听地址 (默认: 0.0.0.0)
  -p, --port PORT    监听端口 (默认: 8765)
```

---

## 测试

### 运行所有测试

```bash
# Python 单元测试
python tests/test_binding.py
python tests/test_communication.py
python tests/test_windows.py
python tests/test_startup.py
python tests/test_full_system.py

# 加密测试
python tests/test_encryption.py

# 远程通信测试
python tests/test_remote.py
python tests/test_remote_encrypted.py

# 中文显示测试
python tests/test_chinese_display.py
```

### 运行演示

```bash
# 基础演示
python demo.py

# 加密通信演示
python demo_encrypted.py
```

### C 核心测试

```bash
# 编译测试
cd build
cmake --build .
./test_protocol
```

---

## 配置文件

配置文件位于 `~/.dogagent/` 目录：

```
~/.dogagent/
├── master_config.json    # 主人端配置
├── dog_config.json       # 狗狗端配置
├── binding.enc           # 绑定信息 (加密)
└── logs/                 # 日志目录
```

### 配置示例

```json
{
  "mode": "auto",
  "relay_host": "localhost",
  "relay_port": 8765,
  "lan_port": 17720,
  "tcp_port": 17721,
  "encryption_enabled": true,
  "command_timeout": 30,
  "heartbeat_interval": 5
}
```

---

## 平台兼容性

| 平台 | 状态 | 说明 |
|------|------|------|
| Linux | ✅ 完全支持 | Ubuntu 20.04+, Debian 10+, CentOS 8+ |
| macOS | ✅ 完全支持 | macOS 11+ (Intel/Apple Silicon) |
| Windows | ✅ 完全支持 | Windows 10/11 (MSVC/MinGW) |

---

## 依赖

### 独立可执行文件 (推荐)

**零依赖！** 无需安装 Python 或任何库。

### Python 版本

| 依赖项 | 主人端 | 狗狗端 | 说明 |
|--------|--------|--------|------|
| **Python 3.8+** | ✅ 必需 | ✅ 必需 | 运行环境 |
| **标准库** | ✅ | ✅ | socket, hashlib, hmac 等 |
| **rich** | ⚠️ 可选 | ❌ 不需要 | TUI 界面美化 |
| **websockets** | ⚠️ 可选 | ❌ 不需要 | WebSocket 通信 |

### 设计理念

**主人端 (Master)**
- 完整功能，支持所有通信模式
- 美观界面，使用 rich 库提供 TUI
- 灵活通信，支持 WebSocket 和 HTTP

**狗狗端 (Dog)**
- **零外部依赖** - 仅使用 Python 标准库
- **独立可执行** - 可打包为单个文件
- **自适应** - 自动选择最佳通信方式
- **自主运行** - 无需主人干预配置

---

## 构建指南

### 构建独立可执行文件

```bash
# 安装 PyInstaller
pip install pyinstaller

# Windows
scripts\build_executable.bat

# Linux
chmod +x scripts/build_linux.sh
./scripts/build_linux.sh

# macOS
chmod +x scripts/build_macos.sh
./scripts/build_macos.sh
```

### 使用 GitHub Actions 自动构建

1. Fork 项目到 GitHub
2. 推送代码触发构建
3. 在 Actions 页面下载可执行文件
4. 推送到 main 分支自动创建 Release

详见 [BUILD_GUIDE.md](BUILD_GUIDE.md)

---

## 开发指南

### 添加新命令

1. 在 `dog/dog_standalone.py` 的 `DogCore.commands` 字典中添加映射
2. 实现对应的处理函数
3. 在 `master/commands.py` 中添加命令级别检测

### 扩展通信层

1. 在 `core/src/` 中实现新的通信模块
2. 在 `core/include/` 中添加头文件
3. 更新 CMakeLists.txt

### 自定义加密

修改 `dog/dog_standalone.py` 中的加密算法。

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

### 中文乱码

Windows 下如果出现中文乱码，确保终端使用 UTF-8 编码：

```cmd
chcp 65001
```

### 端口被占用

```bash
# Linux/macOS
lsof -i :17720
lsof -i :17721

# Windows
netstat -ano | findstr :17720
netstat -ano | findstr :17721
```

### 防火墙设置

```bash
# Linux (ufw)
sudo ufw allow 17720/udp
sudo ufw allow 17721/tcp

# Windows
# 控制面板 -> 系统和安全 -> Windows Defender 防火墙 -> 入站规则
```

---

## 文件清单

```
dog/dog_standalone.py          # 独立版本源码 (零外部依赖)
dog/dog_standalone.spec        # PyInstaller 打包配置
scripts/build_executable.bat   # Windows 构建脚本
scripts/build_linux.sh         # Linux 构建脚本
scripts/build_macos.sh         # macOS 构建脚本
.github/workflows/build.yml    # GitHub Actions 工作流
BUILD_GUIDE.md                 # 详细构建指南
DEPENDENCIES.md                # 依赖说明
```

---

## License

MIT License

---

## 致谢

- [libsodium](https://doc.libsodium.org/) - 加密库
- [websockets](https://websockets.readthedocs.io/) - WebSocket 库
- [rich](https://rich.readthedocs.io/) - TUI 界面库
- [PyInstaller](https://pyinstaller.org/) - Python 打包工具

---

<p align="center">
  🐕 DogAgent - 忠诚伙伴，永不分离
</p>
