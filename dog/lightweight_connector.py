#!/usr/bin/env python3

import sys
import os
import json
import time
import socket
import struct
import threading
import urllib.request
import urllib.parse
import http.client
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dog.crypto import KeyExchange, DogAgentCrypto

class LightweightConnector:
    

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
        self.message_queue = []
        self.lock = threading.Lock()

    def connect(self):
        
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
                    print(f"🔑 加密模块已初始化")

                return True
            else:
                print(f"❌ 连接失败: HTTP {response.status}")
                return False

        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False

    def register(self, role='dog', pairing_code=None):
        
        if not self.connected:
            return False

        data = {
            'type': 'register',
            'role': role,
            'pairing_code': pairing_code
        }

        response = self._send_request('/register', data)
        if response and response.get('type') == 'register_success':
            self.client_id = response.get('client_id')
            self.auth_token = response.get('auth_token')
            print(f"✅ 注册成功: ID={self.client_id}")

            self.polling = True
            threading.Thread(target=self._poll_messages, daemon=True).start()

            return True
        else:
            print(f"❌ 注册失败: {response}")
            return False

    def _send_request(self, path, data):
        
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
            else:
                return None
        except Exception as e:
            print(f"请求失败: {e}")
            return None

    def _poll_messages(self):
        
        while self.polling and self.connected:
            try:
                response = self._send_request(f'/poll/{self.client_id}', {})
                if response and response.get('type') == 'messages':
                    messages = response.get('messages', [])
                    for msg in messages:
                        self._process_message(msg)

                time.sleep(0.5)
            except Exception as e:
                time.sleep(1)

    def _process_message(self, data):
        
        msg_type = data.get('type')

        if msg_type == 'relay':
            from_id = data.get('from_id')
            is_encrypted = data.get('encrypted', False)
            raw_data = data.get('data', '')

            if is_encrypted and self.crypto:
                try:
                    encrypted_bytes = bytes.fromhex(raw_data)
                    message_content = self.crypto.decrypt_message(encrypted_bytes)
                except Exception as e:
                    print(f"❌ 解密失败: {e}")
                    return
            else:
                message_content = json.loads(raw_data)

            if message_content.get('type') == 'key_exchange':
                self._process_key_exchange(from_id, message_content)
                return

            if message_content.get('type') == 'command':
                self._handle_command(from_id, message_content)

    def _process_key_exchange(self, from_id, message):
        
        peer_public_hex = message.get('public_key')
        if not peer_public_hex:
            return

        peer_public = bytes.fromhex(peer_public_hex)
        self.peer_public_key = peer_public
        self.master_id = from_id

        if self.key_exchange:
            self.key_exchange.process_peer_key(peer_public)
            print(f"🔒 已与 {from_id} 建立加密通道")

            self.exchange_keys(from_id)

    def exchange_keys(self, target_id):
        
        if not self.encryption_enabled or not self.key_exchange:
            return False

        my_public = self.key_exchange.get_public_key()
        self.relay_message(target_id, {
            'type': 'key_exchange',
            'public_key': my_public.hex()
        })

        print(f"🔑 已发送公钥给 {target_id}")
        return True

    def relay_message(self, target_id, message):
        
        if not self.connected:
            return False

        if self.crypto and self.peer_public_key:
            encrypted = self.crypto.encrypt_message(message)
            data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': True,
                'data': encrypted.hex()
            }
        else:
            data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': False,
                'data': json.dumps(message)
            }

        response = self._send_request('/relay', data)
        return response and response.get('type') == 'relay_success'

    def _handle_command(self, from_id, message):
        
        command_text = message.get('text')
        print(f"👤 收到主人命令: {command_text}")

        result = self._execute_command(command_text)

        self.send_result(from_id, result)

    def _execute_command(self, command_text):
        
        from dog.core import DogCore
        from dog.dog import DogAgentDog
        from master.commands import Command

        dog = DogAgentDog('temp_config.json')
        core = DogCore(dog)

        cmd = Command(command_text)
        result = core.execute(cmd)

        dog.stop()
        return result

    def send_result(self, target_id, result):
        
        message = {
            'type': 'result',
            'result': result
        }
        return self.relay_message(target_id, message)

    def disconnect(self):
        
        self.polling = False
        self.connected = False
        if self.client_id:
            self._send_request(f'/disconnect/{self.client_id}', {})

    def stop(self):
        
        self.disconnect()
