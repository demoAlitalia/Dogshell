#!/usr/bin/env python3
"""DogAgent Dog - Connector"""

import os
import sys
import time
import socket
import struct
import json
import threading
import uuid
from pathlib import Path

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.protocol import (
    MessageType, MsgHeader, MSG_HEADER_SIZE, DOGAGENT_MAGIC,
    pack_message, unpack_message, pack_json_message, unpack_json_message,
    pack_key_exchange, unpack_key_exchange, pack_heartbeat, pack_command_result
)
from dog.crypto import KeyExchange, DogAgentCrypto


class DogConnector:
    """Connects to master via LAN/Cloud/P2P"""

    def __init__(self, config):
        self.config = config
        self.connected = False
        self.master_id = None
        self.binding_info = None

        # 加密相关
        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = config.get('encryption_enabled', True)

        # State
        self._sock = None
        self._thread = None
        self._command_queue = []
        self._result_queue = []
        self.running = False

    def start_broadcasting(self):
        """Start UDP broadcasting to find master"""
        def broadcaster():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

                dog_id = self.config.dog_id.encode()[:16]
                # Pad to 16 bytes
                dog_id = dog_id.ljust(16, b'\0')

                while self.running:
                    # Create broadcast message (24 bytes: magic + id + role + flags + tcp_port)
                    broadcast = struct.pack('!I16sBBH',
                        DOGAGENT_MAGIC,  # magic "WOOF"
                        dog_id,          # id
                        2,               # role = dog
                        0,               # flags
                        self.config.get('tcp_port', 17721))  # tcp_port

                    sock.sendto(broadcast, ('<broadcast>', self.config.get('lan_port', 17720)))
                    time.sleep(self.config.get('broadcast_interval', 2))

                sock.close()
            except Exception as e:
                print(f"Broadcast error: {e}")

        self.running = True
        self._thread = threading.Thread(target=broadcaster, daemon=True)
        self._thread.start()

    def wait_for_master(self, timeout=30):
        """Wait for master to connect"""
        try:
            # Start TCP server
            server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind(('', self.config.get('tcp_port', 17721)))
            server_sock.listen(1)
            server_sock.settimeout(timeout)

            try:
                conn, addr = server_sock.accept()
                print(f"\n收到连接来自: {addr[0]}")
                self._sock = conn
                self.connected = True
                self.master_id = addr[0]

                # 初始化加密
                if self.encryption_enabled:
                    self.key_exchange = KeyExchange()
                    self.crypto = self.key_exchange.get_crypto()
                    self._exchange_keys()

                return addr
            except socket.timeout:
                return None
            finally:
                server_sock.close()

        except Exception as e:
            print(f"Wait error: {e}")
            return None

    def _exchange_keys(self):
        """与主人端交换公钥"""
        try:
            # 接收主人公钥 (使用统一的16字节头部)
            header_data = self._sock.recv(MSG_HEADER_SIZE)
            if len(header_data) >= MSG_HEADER_SIZE:
                header = MsgHeader.deserialize(header_data)
                if header.msg_type == MessageType.KEY_EXCHANGE:
                    peer_public = self._sock.recv(header.payload_len)
                    self.key_exchange.process_peer_key(peer_public)

                    # 发送狗狗公钥 (使用统一的16字节头部)
                    my_public = self.key_exchange.get_public_key()
                    response = pack_key_exchange(my_public)
                    self._sock.sendall(response)
                    print("加密通道已建立")
        except Exception as e:
            print(f"密钥交换失败: {e}")
            self.encryption_enabled = False

    def establish_binding(self, master_addr):
        """Establish binding with master"""
        try:
            # Wait for pairing code from master
            data = self._sock.recv(1024)
            if not data:
                return False

            # Create binding info
            self.binding_info = {
                'master_addr': master_addr[0] if isinstance(master_addr, tuple) else master_addr,
                'dog_id': self.config.dog_id,
                'master_id': str(uuid.uuid4()),
                'created_at': time.time(),
            }

            # Send acceptance
            response = json.dumps({
                'status': 'accepted',
                'dog_id': self.config.dog_id,
            })
            self._sock.sendall(response.encode())

            return True

        except Exception as e:
            print(f"Binding error: {e}")
            return False

    def load_binding(self, binding_path):
        """Load existing binding"""
        try:
            binding_file = Path.home() / '.dogagent' / 'dog_binding.json'
            if binding_file.exists():
                with open(binding_file, 'r') as f:
                    self.binding_info = json.load(f)
                    self.master_id = self.binding_info.get('master_addr')
                return True
        except Exception:
            pass
        return False

    def send_heartbeat(self):
        """Send heartbeat to master"""
        if not self.connected or not self._sock:
            return

        try:
            if self.encryption_enabled and self.crypto:
                # 加密心跳消息
                message = {'type': 'heartbeat', 'timestamp': time.time()}
                encrypted = self.crypto.encrypt_message(message)
                data = pack_message(MessageType.HEARTBEAT, encrypted)
                self._sock.sendall(data)
            else:
                # 使用统一的16字节头部发送心跳
                heartbeat = pack_heartbeat()
                self._sock.sendall(heartbeat)
        except Exception:
            self.connected = False

    def has_command(self):
        """Check if there's a command waiting"""
        return len(self._command_queue) > 0

    def get_command(self):
        """Get next command from queue"""
        if self._command_queue:
            return self._command_queue.pop(0)
        return None

    def send_result(self, result):
        """Send command result to master"""
        if not self.connected or not self._sock:
            return

        try:
            if self.encryption_enabled and self.crypto:
                # 加密结果
                message = {'result': result}
                encrypted = self.crypto.encrypt_message(message)
                data = pack_message(MessageType.COMMAND_RESULT, encrypted)
                self._sock.sendall(data)
            else:
                # 使用统一的协议格式
                data = pack_command_result(command_id='', success=True, result=result)
                self._sock.sendall(data)
        except Exception:
            self.connected = False

    def receive_command(self):
        """Receive command from master"""
        if not self.connected or not self._sock:
            return None

        try:
            # 接收统一的16字节头部
            header_data = self._sock.recv(MSG_HEADER_SIZE)
            if not header_data or len(header_data) < MSG_HEADER_SIZE:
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
                # 解密命令
                message = self.crypto.decrypt_message(payload)
                return message
            else:
                # 解析JSON命令
                return json.loads(payload.decode('utf-8'))

        except Exception as e:
            print(f"Receive error: {e}")
            return None

    def disconnect(self):
        """Disconnect from master"""
        self.connected = False
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except:
                pass
            self._sock = None
