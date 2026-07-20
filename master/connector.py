#!/usr/bin/env python3

import os
import sys
import time
import socket
import struct
import json
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.protocol import (
    MessageType, MsgHeader, MSG_HEADER_SIZE, DOGAGENT_MAGIC,
    pack_message, unpack_message, pack_json_message, unpack_json_message,
    pack_key_exchange, unpack_key_exchange, pack_command, pack_status_request
)
from shared.c_binding import get_c_library, is_c_available
from master.crypto import KeyExchange, DogAgentCrypto

class MasterConnector:
    

    def __init__(self, config):
        self.config = config
        self.connected = False
        self.dog_id = None
        self.binding_info = None

        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = config.get('encryption_enabled', True)

        self.clib = get_c_library() if is_c_available() else None

        self._sock = None
        self._thread = None
        self._result_queue = []

    def start_binding(self):
        

        import random
        import string
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

        if self.encryption_enabled:
            self.key_exchange = KeyExchange()
            self.crypto = self.key_exchange.get_crypto()

        self._start_discovery_listener()

        return code

    def _start_discovery_listener(self):
        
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

                            magic = struct.unpack('!I', data[0:4])[0]
                            if magic == DOGAGENT_MAGIC:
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
        

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((ip, self.config.get('tcp_port', 17721)))
            self._sock = sock
            self.connected = True
            print(f"已连接到狗狗: {ip}")

            if self.encryption_enabled and self.key_exchange:
                self._exchange_keys()
        except Exception as e:
            print(f"Connection failed: {e}")

    def _exchange_keys(self):
        
        try:

            my_public = self.key_exchange.get_public_key()
            data = pack_key_exchange(my_public)
            self._sock.sendall(data)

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
        
        start = time.time()
        while time.time() - start < timeout:
            if self.connected:
                return True
            time.sleep(0.5)
        return False

    def send_command(self, command):
        
        if not self.connected or not self._sock:
            return False

        try:
            if self.encryption_enabled and self.crypto:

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

                data = pack_command(command.id, command.text, command.level)
                self._sock.sendall(data)

            return True
        except Exception as e:
            print(f"Send error: {e}")
            return False

    def wait_result(self, timeout=30):
        
        if not self._sock:
            return None

        self._sock.settimeout(timeout)
        try:

            header_data = self._sock.recv(MSG_HEADER_SIZE)
            if len(header_data) < MSG_HEADER_SIZE:
                return None

            header = MsgHeader.deserialize(header_data)

            payload = b''
            while len(payload) < header.payload_len:
                chunk = self._sock.recv(header.payload_len - len(payload))
                if not chunk:
                    return None
                payload += chunk

            if self.encryption_enabled and self.crypto:

                decrypted = self.crypto.decrypt_message(payload)
                return decrypted.get('result', '')
            else:

                result_data = json.loads(payload.decode('utf-8'))
                return result_data.get('result', '')

        except socket.timeout:
            return None
        except Exception as e:
            print(f"Receive error: {e}")
            return None

    def get_status(self):
        
        if not self.connected:
            return None

        try:

            if self.encryption_enabled and self.crypto:
                message = {'type': 'status_request'}
                encrypted = self.crypto.encrypt_message(message)
                data = pack_message(MessageType.STATUS_REQUEST, encrypted)
                self._sock.sendall(data)
            else:
                data = pack_status_request()
                self._sock.sendall(data)

            return self.wait_result(timeout=5)
        except Exception:
            return None

    def find_dog(self):
        

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

            import uuid
            my_id = uuid.uuid4().bytes[:16]
            broadcast = struct.pack('!I16sBBH',
                DOGAGENT_MAGIC,
                my_id,
                1,
                0,
                self.config.get('tcp_port', 17721))

            sock.sendto(broadcast, ('<broadcast>', self.config.get('lan_port', 17720)))
            sock.close()
            return True
        except Exception:
            return False

    def disconnect(self):
        
        self.connected = False
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except:
                pass
            self._sock = None
