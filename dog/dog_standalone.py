#!/usr/bin/env python3
"""
DogAgent Dog - 独立可执行文件版本
零外部依赖，可打包为单个可执行文件
"""

import sys
import os
import platform
import socket
import struct
import json
import time
import threading
import hashlib
import hmac
import secrets
import subprocess
import signal
import argparse
import http.client
from pathlib import Path

# Windows 终端编码修复
if platform.system() == 'Windows':
    try:
        subprocess.run('chcp 65001', shell=True, capture_output=True)
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass


# ==================== 加密模块 ====================

class DogAgentCrypto:
    """DogAgent 加密类 - 纯标准库实现"""

    KEY_SIZE = 32
    NONCE_SIZE = 12
    TAG_SIZE = 16

    def __init__(self):
        self.shared_key = None
        self.my_secret = None
        self.my_public = None
        self.peer_public = None

    def generate_keypair(self):
        self.my_secret = secrets.token_bytes(self.KEY_SIZE)
        self.my_public = hashlib.sha256(self.my_secret).digest()
        return self.my_public, self.my_secret

    def derive_shared_key(self, peer_public):
        if not self.my_secret:
            raise ValueError("密钥对未生成")
        combined = bytes(a ^ b for a, b in zip(self.my_public, peer_public))
        self.shared_key = hashlib.sha256(combined).digest()
        self.peer_public = peer_public
        return self.shared_key

    def encrypt(self, plaintext):
        if not self.shared_key:
            raise ValueError("共享密钥未派生")
        nonce = secrets.token_bytes(self.NONCE_SIZE)
        key_stream = self._generate_key_stream(nonce, len(plaintext))
        ciphertext = bytes(a ^ b for a, b in zip(plaintext, key_stream))
        tag = hmac.new(self.shared_key, nonce + ciphertext, hashlib.sha256).digest()[:self.TAG_SIZE]
        return nonce, ciphertext, tag

    def decrypt(self, nonce, ciphertext, tag):
        if not self.shared_key:
            raise ValueError("共享密钥未派生")
        expected_tag = hmac.new(self.shared_key, nonce + ciphertext, hashlib.sha256).digest()[:self.TAG_SIZE]
        if not hmac.compare_digest(tag, expected_tag):
            raise ValueError("认证失败：数据可能被篡改")
        key_stream = self._generate_key_stream(nonce, len(ciphertext))
        return bytes(a ^ b for a, b in zip(ciphertext, key_stream))

    def _generate_key_stream(self, nonce, length):
        key_stream = b''
        counter = 0
        while len(key_stream) < length:
            block = hmac.new(self.shared_key, nonce + struct.pack('>I', counter), hashlib.sha256).digest()
            key_stream += block
            counter += 1
        return key_stream[:length]

    def encrypt_message(self, message):
        plaintext = json.dumps(message, ensure_ascii=False).encode('utf-8')
        nonce, ciphertext, tag = self.encrypt(plaintext)
        return nonce + tag + ciphertext

    def decrypt_message(self, encrypted):
        if len(encrypted) < self.NONCE_SIZE + self.TAG_SIZE:
            raise ValueError("加密数据太短")
        nonce = encrypted[:self.NONCE_SIZE]
        tag = encrypted[self.NONCE_SIZE:self.NONCE_SIZE + self.TAG_SIZE]
        ciphertext = encrypted[self.NONCE_SIZE + self.TAG_SIZE:]
        plaintext = self.decrypt(nonce, ciphertext, tag)
        return json.loads(plaintext.decode('utf-8'))


class KeyExchange:
    """密钥交换类"""

    def __init__(self):
        self.crypto = DogAgentCrypto()
        self.my_public, self.my_secret = self.crypto.generate_keypair()

    def get_public_key(self):
        return self.my_public

    def process_peer_key(self, peer_public):
        return self.crypto.derive_shared_key(peer_public)

    def get_crypto(self):
        return self.crypto


# ==================== 命令执行模块 ====================

class Command:
    """命令类"""

    def __init__(self, text, level=None):
        self.text = text
        self.level = level or self._detect_level(text)

    def _detect_level(self, text):
        simple = ['坐下', '叫一声', '趴下', '握手', '转圈', '站起', 'status']
        if text.lower() in simple:
            return 1
        tools = ['查看', '运行', '执行', '删除', '移动', '复制']
        if any(t in text.lower() for t in tools):
            return 2
        complex_words = ['整理', '分析', '创建', '搜索']
        if any(w in text.lower() for w in complex_words):
            return 3
        patrol = ['巡逻', '监控', '守护']
        if any(p in text.lower() for p in patrol):
            return 4
        return 2


class DogCore:
    """核心执行引擎"""

    def __init__(self):
        self.commands = {
            '坐下': lambda a: "🐕 坐下了！汪！",
            '叫一声': lambda a: "🐕 汪汪汪！",
            '趴下': lambda a: "🐕 趴下了，等待下一个指令",
            '握手': lambda a: "🐕 伸出爪子，握手！",
            '转圈': lambda a: "🐕 转了一个圈！",
            '站起': lambda a: "🐕 站起来了！",
            'status': self._cmd_status,
            '运行': self._cmd_run,
            '执行': self._cmd_run,
        }
        self.patrol_active = False

    def execute(self, command):
        try:
            parts = command.text.split(' ', 1)
            cmd_type = parts[0]
            args = parts[1] if len(parts) > 1 else ''

            handler = self.commands.get(cmd_type)
            if handler:
                return handler(args)

            if command.level >= 3:
                return f"🐕 收到复杂指令: {command.text}\n需要AI引擎支持才能执行此类指令"

            if command.level == 4:
                self.patrol_active = not self.patrol_active
                if self.patrol_active:
                    return "🐕 进入巡逻模式，将持续监控并报告异常！"
                else:
                    return "🐕 退出巡逻模式"

            return f"🐕 执行: {command.text}"
        except Exception as e:
            return f"执行错误: {str(e)}"

    def _cmd_status(self, args):
        info = {
            'platform': platform.system(),
            'hostname': platform.node(),
            'status': '忠诚守候中',
            'pid': os.getpid(),
        }
        return json.dumps(info, ensure_ascii=False)

    def _cmd_run(self, args):
        if not args:
            return "请指定要运行的命令"
        try:
            if platform.system() == 'Windows':
                cmd = f'chcp 65001 >nul && {args}'
            else:
                cmd = args

            result = subprocess.run(
                cmd, shell=True, capture_output=True, timeout=30,
                encoding='utf-8', errors='replace'
            )
            output = (result.stdout or '') + (result.stderr or '')
            if len(output) > 1000:
                output = output[:1000] + "\n... (truncated)"
            return output.strip() if output else "命令执行完成（无输出）"
        except subprocess.TimeoutExpired:
            return "命令执行超时（30秒）"
        except Exception as e:
            return f"执行失败: {str(e)}"


# ==================== 通信模块 ====================

class DogConnector:
    """本地连接器"""

    def __init__(self, config):
        self.config = config
        self.connected = False
        self.master_id = None
        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = True
        self._sock = None
        self._server_sock = None

    def start_broadcasting(self):
        """开始广播"""
        def broadcaster():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                dog_id = self.config.get('dog_id', 'unknown').encode()[:16].ljust(16, b'\0')
                while self.running:
                    broadcast = struct.pack('!I16sBBH',
                        0x574F4F46, dog_id, 2, 0,
                        self.config.get('tcp_port', 17721))
                    sock.sendto(broadcast, ('<broadcast>', self.config.get('lan_port', 17720)))
                    time.sleep(2)
                sock.close()
            except:
                pass

        self.running = True
        threading.Thread(target=broadcaster, daemon=True).start()

    def wait_for_master(self, timeout=30):
        """等待主人连接"""
        try:
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind(('', self.config.get('tcp_port', 17721)))
            server_sock.listen(1)
            server_sock.settimeout(timeout)

            try:
                conn, addr = server_sock.accept()
                print(f"\n📡 收到连接来自: {addr[0]}")
                self._sock = conn
                self.connected = True
                self.master_id = addr[0]

                if self.encryption_enabled:
                    self.key_exchange = KeyExchange()
                    self.crypto = self.key_exchange.get_crypto()

                return addr
            except socket.timeout:
                return None
            finally:
                server_sock.close()
        except Exception as e:
            print(f"Wait error: {e}")
            return None

    def receive_command(self):
        """接收命令"""
        if not self.connected or not self._sock:
            return None
        try:
            header = self._sock.recv(8)
            if not header or len(header) < 8:
                return None
            magic, length = struct.unpack('!II', header)
            if magic != 0x574F4F46:
                return None
            data = b''
            while len(data) < length:
                chunk = self._sock.recv(length - len(data))
                if not chunk:
                    return None
                data += chunk
            if self.encryption_enabled and self.crypto:
                return self.crypto.decrypt_message(data)
            else:
                return json.loads(data.decode('utf-8'))
        except:
            return None

    def send_result(self, result):
        """发送结果"""
        if not self.connected or not self._sock:
            return False
        try:
            if self.encryption_enabled and self.crypto:
                encrypted = self.crypto.encrypt_message({'result': result})
                header = struct.pack('!II', 0x574F4F46, len(encrypted))
                self._sock.sendall(header + encrypted)
            else:
                data = result.encode('utf-8')
                header = struct.pack('!II', 0x574F4F46, len(data))
                self._sock.sendall(header + data)
            return True
        except:
            self.connected = False
            return False

    def disconnect(self):
        """断开连接"""
        self.connected = False
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except:
                pass
            self._sock = None


class RemoteConnector:
    """远程连接器 - 纯标准库实现"""

    def __init__(self, config):
        self.config = config
        self.relay_host = config.get('relay_host', 'localhost')
        self.relay_port = config.get('relay_port', 8765)
        self.client_id = None
        self.auth_token = None
        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = True
        self.peer_public_key = None
        self.master_id = None
        self.connected = False
        self.polling = False

    def connect(self):
        """连接到中继服务器"""
        try:
            conn = http.client.HTTPConnection(self.relay_host, self.relay_port, timeout=5)
            conn.request("GET", "/ping")
            response = conn.getresponse()
            conn.close()
            if response.status == 200:
                self.connected = True
                print(f"✅ 已连接到中继服务器: {self.relay_host}:{self.relay_port}")
                if self.encryption_enabled:
                    self.key_exchange = KeyExchange()
                    self.crypto = self.key_exchange.get_crypto()
                return True
            return False
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False

    def register(self, role='dog', pairing_code=None):
        """注册到中继服务器"""
        if not self.connected:
            return False
        data = {'type': 'register', 'role': role, 'pairing_code': pairing_code}
        response = self._send_request('/register', data)
        if response and response.get('type') == 'register_success':
            self.client_id = response.get('client_id')
            self.auth_token = response.get('auth_token')
            print(f"✅ 注册成功: ID={self.client_id}")
            self.polling = True
            threading.Thread(target=self._poll_messages, daemon=True).start()
            return True
        return False

    def _send_request(self, path, data):
        """发送 HTTP 请求"""
        try:
            conn = http.client.HTTPConnection(self.relay_host, self.relay_port, timeout=10)
            headers = {'Content-Type': 'application/json'}
            if self.auth_token:
                headers['Authorization'] = f'Bearer {self.auth_token}'
            conn.request("POST", path, json.dumps(data).encode('utf-8'), headers)
            response = conn.getresponse()
            conn.close()
            if response.status == 200:
                return json.loads(response.read().decode('utf-8'))
            return None
        except:
            return None

    def _poll_messages(self):
        """轮询消息"""
        while self.polling and self.connected:
            try:
                response = self._send_request(f'/poll/{self.client_id}', {})
                if response and response.get('type') == 'messages':
                    for msg in response.get('messages', []):
                        self._process_message(msg)
                time.sleep(0.5)
            except:
                time.sleep(1)

    def _process_message(self, data):
        """处理消息"""
        if data.get('type') == 'relay':
            from_id = data.get('from_id')
            is_encrypted = data.get('encrypted', False)
            raw_data = data.get('data', '')
            if is_encrypted and self.crypto:
                try:
                    encrypted_bytes = bytes.fromhex(raw_data)
                    message_content = self.crypto.decrypt_message(encrypted_bytes)
                except:
                    return
            else:
                message_content = json.loads(raw_data)
            if message_content.get('type') == 'key_exchange':
                self._process_key_exchange(from_id, message_content)
            elif message_content.get('type') == 'command':
                self._handle_command(from_id, message_content)

    def _process_key_exchange(self, from_id, message):
        """处理密钥交换"""
        peer_public_hex = message.get('public_key')
        if peer_public_hex and self.key_exchange:
            peer_public = bytes.fromhex(peer_public_hex)
            self.peer_public_key = peer_public
            self.master_id = from_id
            self.key_exchange.process_peer_key(peer_public)
            print(f"🔒 已与 {from_id} 建立加密通道")
            self.exchange_keys(from_id)

    def exchange_keys(self, target_id):
        """交换公钥"""
        if self.encryption_enabled and self.key_exchange:
            my_public = self.key_exchange.get_public_key()
            self.relay_message(target_id, {'type': 'key_exchange', 'public_key': my_public.hex()})
            return True
        return False

    def relay_message(self, target_id, message):
        """通过中继发送消息"""
        if not self.connected:
            return False
        if self.crypto and self.peer_public_key:
            encrypted = self.crypto.encrypt_message(message)
            data = {'type': 'relay', 'target_id': target_id, 'encrypted': True, 'data': encrypted.hex()}
        else:
            data = {'type': 'relay', 'target_id': target_id, 'encrypted': False, 'data': json.dumps(message)}
        response = self._send_request('/relay', data)
        return response and response.get('type') == 'relay_success'

    def _handle_command(self, from_id, message):
        """处理命令"""
        command_text = message.get('text')
        print(f"👤 收到主人命令: {command_text}")
        core = DogCore()
        cmd = Command(command_text)
        result = core.execute(cmd)
        self.send_result(from_id, result)

    def send_result(self, target_id, result):
        """发送结果"""
        return self.relay_message(target_id, {'type': 'result', 'result': result})

    def disconnect(self):
        """断开连接"""
        self.polling = False
        self.connected = False
        if self.client_id:
            self._send_request(f'/disconnect/{self.client_id}', {})

    def stop(self):
        """停止"""
        self.disconnect()


# ==================== 配置管理 ====================

class DogConfig:
    """配置管理"""

    def __init__(self, config_path=None):
        self.config_dir = Path.home() / '.dogagent'
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = config_path or str(self.config_dir / 'dog_config.json')
        self.config = self._load_config()
        if not self.config.get('dog_id'):
            import uuid
            self.config['dog_id'] = str(uuid.uuid4())
            self.save()

    def _load_config(self):
        config = {
            'mode': 'auto',
            'relay_host': 'localhost',
            'relay_port': 8765,
            'lan_port': 17720,
            'tcp_port': 17721,
            'encryption_enabled': True,
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    config.update(json.load(f))
            except:
                pass
        return config

    def save(self):
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def set(self, key, value):
        self.config[key] = value
        self.save()

    @property
    def dog_id(self):
        return self.config.get('dog_id')


# ==================== 寻主模块 ====================

class FindMaster:
    """寻主模块"""

    def __init__(self, connector):
        self.connector = connector
        self.finding = False
        self.max_attempts = 60

    def start_finding(self):
        """开始寻主"""
        self.finding = True
        print("\033[93m🐕 进入寻主模式...\033[0m")
        threading.Thread(target=self._find_loop, daemon=True).start()

    def _find_loop(self):
        """寻主循环"""
        attempt = 0
        while self.finding and attempt < self.max_attempts:
            attempt += 1
            print(f"\r🐕 寻主中... ({attempt}/{self.max_attempts})", end="", flush=True)
            time.sleep(5)
        if self.finding:
            print(f"\n\033[91m🐕 寻主超时\033[0m")

    def stop(self):
        self.finding = False


# ==================== 主程序 ====================

class DogAgent:
    """狗狗端主程序"""

    def __init__(self, config_path=None):
        self.config = DogConfig(config_path)
        self.core = DogCore()
        self.connector = DogConnector(self.config)
        self.remote_connector = RemoteConnector(self.config)
        self.finder = FindMaster(self.connector)
        self.running = False

    def start(self):
        """启动程序"""
        self.running = True
        signal.signal(signal.SIGINT, self._signal_handler)

        print("""
╔═══════════════════════════════════════════════════════════════╗
║                    🐕 DogAgent 狗狗端                        ║
║                    忠诚伙伴，永不分离                         ║
╚═══════════════════════════════════════════════════════════════╝
""")

        # 选择连接模式
        mode = self.config.get('mode', 'auto')

        if mode == 'lan' or mode == 'auto':
            print("📡 尝试局域网连接...")
            self.connector.start_broadcasting()
            master = self.connector.wait_for_master(timeout=10)
            if master:
                print(f"✅ 已连接到主人: {master[0]}")
                self._run_local()
                return

        if mode == 'cloud' or mode == 'auto':
            print("☁️ 尝试云端连接...")
            if self.remote_connector.connect():
                if self.remote_connector.register():
                    print("✅ 已连接到云端，等待主人指令...")
                    self._run_remote()
                    return

        # 进入寻主模式
        print("🐕 未找到主人，进入寻主模式...")
        self.finder.start_finding()

        # 持续尝试连接
        while self.running:
            time.sleep(1)
            if self.connector.connected or self.remote_connector.connected:
                break

    def _run_local(self):
        """本地模式运行"""
        while self.running and self.connector.connected:
            cmd_data = self.connector.receive_command()
            if cmd_data:
                text = cmd_data.get('text', '')
                print(f"👤 收到命令: {text}")
                cmd = Command(text)
                result = self.core.execute(cmd)
                print(f"🐕 执行结果: {result}")
                self.connector.send_result(result)
            time.sleep(0.1)

    def _run_remote(self):
        """远程模式运行"""
        while self.running and self.remote_connector.connected:
            time.sleep(1)

    def stop(self):
        """停止程序"""
        self.running = False
        self.connector.disconnect()
        self.remote_connector.disconnect()
        self.finder.stop()

    def _signal_handler(self, signum, frame):
        self.stop()
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description='DogAgent Dog - 忠诚伙伴狗狗端')
    parser.add_argument('-c', '--config', help='配置文件路径')
    parser.add_argument('-m', '--mode', choices=['lan', 'cloud', 'auto'], default='auto', help='连接模式')
    parser.add_argument('--relay-host', help='中继服务器地址')
    parser.add_argument('--relay-port', type=int, help='中继服务器端口')
    parser.add_argument('-b', '--bind', action='store_true', help='强制重新绑定')
    args = parser.parse_args()

    dog = DogAgent(args.config)

    if args.mode:
        dog.config.set('mode', args.mode)
    if args.relay_host:
        dog.config.set('relay_host', args.relay_host)
    if args.relay_port:
        dog.config.set('relay_port', args.relay_port)
    if args.bind:
        dog.config.set('bound', False)

    dog.start()


if __name__ == '__main__':
    main()
