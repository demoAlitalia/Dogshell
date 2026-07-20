# DogShell

<p align="center">
  <img src="https://img.shields.io/badge/DogShell-v1.0-blue?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-blue?style=for-the-badge" alt="Platform">
  <img src="https://img.shields.io/badge/tests-34%20passed-brightgreen?style=for-the-badge" alt="Tests">
</p>

<p align="center">
  <strong>跨平台 AI Agent 自动化系统</strong><br>
  <sub>主人下发指令，狗狗自主寻主并执行任务</sub>
</p>

---

## 目录

- [简介](#简介)
- [快速开始](#快速开始)
- [系统架构](#系统架构)
- [项目结构](#项目结构)
- [协议设计](#协议设计)
- [指令系统](#指令系统)
- [安全机制](#安全机制)
- [命令行参数](#命令行参数)
- [测试](#测试)
- [配置](#配置)
- [故障排除](#故障排除)
- [开发指南](#开发指南)
- [依赖](#依赖)
- [License](#license)

---

## 简介

DogShell 是一款跨平台 AI Agent 自动化系统，灵感源于"狗狗是人类忠诚伙伴"的理念。

| 特性 | 说明 |
|------|------|
| **跨平台** | Linux / macOS / Windows |
| **三模式通信** | 局域网直连、云端中继（P2P打洞规划中） |
| **端到端加密** | XOR流密码 + HMAC-SHA256，中继无法解密 |
| **混合执行** | 简单指令直接执行，复杂任务 AI 分解 |
| **零依赖部署** | 狗狗端可打包为单个可执行文件 |
| **认主仪式** | 首次运行通过配对码建立信任 |

---

## 快速开始

```bash
git clone https://github.com/demoAlitalia/Dogshell.git
cd Dogshell

# 主人端
python master/master.py

# 狗狗端
python dog/dog.py
```

<details>
<summary>独立可执行文件</summary>

```bash
./dogagent-dog --mode cloud --relay-host your-server.com
```
</details>

<details>
<summary>构建可执行文件</summary>

```bash
pip install pyinstaller
scripts\build_executable.bat          # Windows
./scripts/build_linux.sh              # Linux/macOS
```
</details>

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      主人端 (Master)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │ TUI 界面 │→ │ 命令构建 │→ │ 加密模块 │→ │  连接器    │  │
│  └──────────┘  └──────────┘  └──────────┘  └─────┬──────┘  │
├───────────────────────────────────────────────────┤─────────┤
│                   通信层 (C Core)                  │         │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐│         │
│  │ LAN UDP  │  │ Cloud Relay  │  │   P2P/STUN   ││         │
│  └──────────┘  └──────────────┘  └──────────────┘│         │
├───────────────────────────────────────────────────┴─────────┤
│                      狗狗端 (Dog)                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │ 连接管理 │→ │ 指令解析 │→ │ 加密模块 │→ │  核心引擎  │  │
│  └──────────┘  └──────────┘  └──────────┘  └─────┬──────┘  │
│  ┌──────────┐  ┌──────────┐  ┌───────────────────┴───────┐  │
│  │ 任务执行 │  │ 自主决策 │  │         寻主模块          │  │
│  └──────────┘  └──────────┘  └───────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 项目结构

```
DogShell/
├── core/                    # C 核心通信层
│   ├── include/             # 头文件 (dogagent.h, protocol.h, crypto.h, relay.h)
│   ├── src/                 # 实现文件
│   └── CMakeLists.txt
├── shared/                  # Python 共享模块
│   ├── protocol.py          # 统一协议 (16字节头部)
│   ├── crypto.py            # 统一加密
│   └── c_binding.py         # C 库绑定
├── master/                  # 主人端
├── dog/                     # 狗狗端
├── relay_server.py          # 中继服务器
├── scripts/                 # 构建脚本
├── tests/                   # 测试套件
└── protocol/messages.proto  # 协议参考定义
```

---

## 协议设计

### 消息头部 (16字节)

```
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                         Magic (WOOF)                          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                          Msg ID                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       Payload Length                           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|    Msg Type   |     Flags     |          Reserved              |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### 消息类型

| 类型 | 值 | 说明 |
|------|-----|------|
| HEARTBEAT | 0x01 | 心跳 |
| BIND_* | 0x10-0x12 | 绑定 |
| COMMAND | 0x20 | 命令 |
| COMMAND_RESULT | 0x21 | 结果 |
| STATUS_* | 0x30-0x31 | 状态 |
| WOOF_* | 0x40-0x41 | 广播 |
| KEY_EXCHANGE | 0x50 | 密钥交换 |

---

## 指令系统

| 级别 | 示例 | 说明 |
|------|------|------|
| **L1** | 坐下、叫一声、握手 | 直接响应 |
| **L2** | 运行 echo hello | 系统工具 |
| **L3** | 整理、分析、创建 | AI 分解 |
| **L4** | 巡逻、监控、守护 | 持续监控 |

---

## 安全机制

### 密钥交换

```
主人端                              狗狗端
  │  1. 生成密钥对                    │  1. 生成密钥对
  │  2. 发送 public_a ─────────────> │  2. 接收 public_a
  │  3. 接收 public_b <───────────── │  3. 发送 public_b
  │  4. shared = SHA256(A XOR B)    │  4. shared = SHA256(A XOR B)
  └──────────────────────────────────┘
           加密通道已建立
```

- **密钥派生**: SHA256(公钥A XOR 公钥B)
- **消息加密**: XOR 流密码 + HMAC-SHA256
- **篡改检测**: 认证标签验证
- **随机 Nonce**: 每次加密随机生成

---

## 命令行参数

**狗狗端**
```bash
dogagent-dog -m auto --relay-host HOST -c config.json
```

**主人端**
```bash
python master/master.py -m auto --relay URL -c config.json
```

**中继服务器**
```bash
python relay_server.py -H 0.0.0.0 -p 8765
```

---

## 测试

```bash
python -m pytest tests/ -v
```

34个测试覆盖：协议、加密、通信、绑定、并发、远程中继。

---

## 配置

`~/.dogagent/config.json`

```json
{
  "mode": "auto",
  "relay_host": "localhost",
  "relay_port": 8765,
  "lan_port": 17720,
  "tcp_port": 17721,
  "encryption_enabled": true,
  "command_timeout": 30
}
```

---

## 故障排除

| 问题 | 解决方案 |
|------|----------|
| Linux 权限 | `chmod +x dogagent-dog` |
| macOS 安全 | `xattr -d com.apple.quarantine dogagent-dog` |
| Windows SmartScreen | 右键 → 属性 → 解除锁定 |
| 中文乱码 | `chcp 65001` |
| 端口占用 | `netstat -ano \| findstr :17720` |

---

## 开发指南

**添加新指令**
1. `dog/core.py` 添加执行逻辑
2. `master/commands.py` 添加命令识别

**扩展通信层**
1. `core/src/` 实现模块
2. `core/include/` 添加头文件
3. 更新 `CMakeLists.txt`

---

## 依赖

| 组件 | 依赖 |
|------|------|
| 狗狗端 (独立版) | **零依赖** |
| 狗狗端 (Python) | Python 3.8+ 标准库 |
| 主人端 | Python 3.8+, rich (可选), websockets (可选) |
| C 核心 | libsodium (可选，有 stub 替代) |

---

## License

MIT License

---

<p align="center">
  <sub>DogShell - 忠诚伙伴，永不分离</sub>
</p>
