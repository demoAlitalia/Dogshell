#!/usr/bin/env python3
"""DogAgent Master - Connector (C binding interface)"""

import os
import sys
import time
import socket
import struct
import json
import threading
from pathlib import Path

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.protocol import (
    MessageType, MsgHeader, MSG_HEADER_SIZE, DOGAGENT_MAGIC,
    pack_message, unpack_message, pack_json_message, unpack_json_message,
    pack_key_exchange, unpack_key_exchange, pack_command, pack_status_request
)
from shared.c_binding import get_c_library, is_c_available
from master.crypto import KeyExchange, DogAgentCrypto


class MasterConnector:
    """Connects to the dog via C core library or pure Python fallback"""

    def __init__(self, config):
        self.config = config
        self.connected = False
        self.dog_id = None
        self.binding_info = None

        # 加密相关
        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = config.get('encryption_enabled', True)

        # Try to load C library
        self.clib = get_c_library() if is_c_available() else None

        # State
        self._sock = None
        self._thread = None
        self._result_queue = []

    def start_binding(self):
        """Start binding ceremony, return pairing code"""
        # Generate a 6-character pairing code
        import random
        import string
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

        # 初始化密钥交换
        if self.encryption_enabled:
            self.key_exchange = KeyExchange()
            self.crypto = self.key_exchange.get_crypto()

        # Start UDP listener for discovery
        self._start_discovery_listener()

        return code

    def _start_discovery_listener(self):
        """Start listening for dog broadcasts"""
        def listener():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind(('', self.config.get('lan_port', 17720)))
                sock.settimeout(5)

                while self.running:
                    try:
                        data, addr = sock.recvfrom(1024)
                        if len(data) >= 24:
                            # Parse broadcast message (24 bytes: magic + id + role + flags + tcp_port)
                            magic = struct.unpack('!I', data[0:4])[0]
                            if magic == DOGAGENT_MAGIC:  # "WOOF"
                                print(f"\n发现狗狗广播来自: {addr[0]}")
                                self._handle_dog_found(addr[0], data)
                    except socket.timeout:
                        continue
                    except Exception as e:
                        print(f"Discovery error: {e}")
            except Exception as e:
                print(f"Listener error: {e}")

        self.running = True
        self._thread = threading.Thread(target=listener, daemon=True)
        self._thread.start()

    def _handle_dog_found(self, ip, data):
        """Handle when dog is found"""
        # Try to connect via TCP
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((ip, self.config.get('tcp_port', 17721)))
            self._sock = sock
            self.connected = True
            print(f"已连接到狗狗: {ip}")

            # 如果启用加密，进行密钥交换
            if self.encryption_enabled and self.key_exchange:
                self._exchange_keys()
        except Exception as e:
            print(f"Connection failed: {e}")

    def _exchange_keys(self):
        """与狗狗端交换公钥"""
        try:
            # 发送主人公钥 (使用统一的16字节头部)
            my_public = self.key_exchange.get_public_key()
            data = pack_key_exchange(my_public)
            self._sock.sendall(data)

            # 接收狗狗公钥 (使用统一的16字节头部)
            header_data = self._sock.recv(MSG_HEADER_SIZE)
            if len(header_data) >= MSG_HEADER_SIZE:
                header = MsgHeader.deserialize(header_data)
                if header.msg_type == MessageType.KEY_EXCHANGE:
                    peer_public = self._sock.recv(header.payload_len)
                    self.key_exchange.process_peer_key(peer_public)
                    print("加密通道已建立")
        except Exception as e:
            print(f"密钥交换失败: {e}")
            self.encryption_enabled = False

    def wait_for_dog(self, timeout=30):
        """Wait for dog to connect"""
        start = time.time()
        while time.time() - start < timeout:
            if self.connected:
                return True
            time.sleep(0.5)
        return False

    def send_command(self, command):
        """Send command to dog"""
        if not self.connected or not self._sock:
            return False

        try:
            if self.encryption_enabled and self.crypto:
                # 加密消息
                message = {
                    'id': command.id,
                    'text': command.text,
                    'level': command.level,
                    'created_at': command.created_at
                }
                encrypted = self.crypto.encrypt_message(message)
                data = pack_message(MessageType.COMMAND, encrypted)
                self._sock.sendall(data)
            else:
                # 使用统一的协议格式
                data = pack_command(command.id, command.text, command.level)
                self._sock.sendall(data)

            return True
        except Exception as e:
            print(f"Send error: {e}")
            return False

    def wait_result(self, timeout=30):
        """Wait for command result"""
        if not self._sock:
            return None

        self._sock.settimeout(timeout)
        try:
            # 接收统一的16字节头部
            header_data = self._sock.recv(MSG_HEADER_SIZE)
            if len(header_data) < MSG_HEADER_SIZE:
                return None

            header = MsgHeader.deserialize(header_data)

            # 接收负载
            payload = b''
            while len(payload) < header.payload_len:
                chunk = self._sock.recv(header.payload_len - len(payload))
                if not chunk:
                    return None
                payload += chunk

            if self.encryption_enabled and self.crypto:
                # 解密消息
                decrypted = self.crypto.decrypt_message(payload)
                return decrypted.get('result', '')
            else:
                # 解析JSON结果
                result_data = json.loads(payload.decode('utf-8'))
                return result_data.get('result', '')

        except socket.timeout:
            return None
        except Exception as e:
            print(f"Receive error: {e}")
            return None

    def get_status(self):
        """Get dog status"""
        if not self.connected:
            return None

        try:
            # 发送状态请求
            if self.encryption_enabled and self.crypto:
                message = {'type': 'status_request'}
                encrypted = self.crypto.encrypt_message(message)
                data = pack_message(MessageType.STATUS_REQUEST, encrypted)
                self._sock.sendall(data)
            else:
                data = pack_status_request()
                self._sock.sendall(data)

            # Wait for response
            return self.wait_result(timeout=5)
        except Exception:
            return None

    def find_dog(self):
        """Find the dog"""
        # Try LAN broadcast
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

            # Generate broadcast message (24 bytes: magic + id + role + flags + tcp_port)
            import uuid
            my_id = uuid.uuid4().bytes[:16]
            broadcast = struct.pack('!I16sBBH',
                DOGAGENT_MAGIC,  # magic
                my_id,           # id
                1,               # role = master
                0,               # flags
                self.config.get('tcp_port', 17721))  # tcp_port

            sock.sendto(broadcast, ('<broadcast>', self.config.get('lan_port', 17720)))
            sock.close()
            return True
        except Exception:
            return False

    def disconnect(self):
        """Disconnect from dog"""
        self.connected = False
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except:
                pass
            self._sock = None
