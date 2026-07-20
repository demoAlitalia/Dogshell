#!/usr/bin/env python3

import sys
import os
import json
import time
import asyncio
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

try:
    import websockets
except ImportError:
    print("请安装 websockets: pip install websockets")
    sys.exit(1)

from dog.crypto import KeyExchange, DogAgentCrypto

class RemoteConnector:
    

    def __init__(self, config):
        self.config = config
        self.relay_url = config.get('relay_url', 'ws://localhost:8765')
        self.client_id = None
        self.auth_token = None
        self.pairing_code = None

        self.key_exchange = None
        self.crypto = None
        self.encryption_enabled = True
        self.peer_public_key = None
        self.master_id = None

        self.connected = False
        self.websocket = None
        self.loop = None
        self.thread = None

    async def connect(self):
        
        try:
            self.websocket = await websockets.connect(self.relay_url)
            self.connected = True
            print(f"✅ 已连接到中继服务器: {self.relay_url}")

            if self.encryption_enabled:
                self.key_exchange = KeyExchange()
                self.crypto = self.key_exchange.get_crypto()
                print(f"🔑 加密模块已初始化")

            asyncio.create_task(self.receive_messages())

            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False

    async def register(self, role='dog', pairing_code=None):
        
        if not self.connected:
            return False

        message = {
            'type': 'register',
            'role': role,
            'pairing_code': pairing_code
        }

        await self.websocket.send(json.dumps(message))

        response = await self.websocket.recv()
        data = json.loads(response)

        if data.get('type') == 'register_success':
            self.client_id = data.get('client_id')
            self.auth_token = data.get('auth_token')
            self.pairing_code = data.get('pairing_code')
            print(f"✅ 注册成功: ID={self.client_id}, 配对码={self.pairing_code}")
            return True
        else:
            print(f"❌ 注册失败: {data.get('message')}")
            return False

    async def authenticate(self, auth_token=None, pairing_code=None):
        
        if not self.connected:
            return False

        message = {
            'type': 'auth',
            'auth_token': auth_token or self.auth_token,
            'pairing_code': pairing_code
        }

        await self.websocket.send(json.dumps(message))

        response = await self.websocket.recv()
        data = json.loads(response)

        if data.get('type') == 'auth_success':
            print(f"✅ 认证成功")
            return True
        else:
            print(f"❌ 认证失败: {data.get('message')}")
            return False

    async def exchange_keys(self, target_id):
        
        if not self.encryption_enabled or not self.key_exchange:
            return False

        my_public = self.key_exchange.get_public_key()
        await self.relay_message(target_id, {
            'type': 'key_exchange',
            'public_key': my_public.hex()
        })

        print(f"🔑 已发送公钥给 {target_id}")
        return True

    async def process_key_exchange(self, from_id, message):
        
        peer_public_hex = message.get('public_key')
        if not peer_public_hex:
            return False

        peer_public = bytes.fromhex(peer_public_hex)
        self.peer_public_key = peer_public
        self.master_id = from_id

        if self.key_exchange:
            self.key_exchange.process_peer_key(peer_public)
            print(f"🔒 已与 {from_id} 建立加密通道")
            return True

        return False

    async def relay_message(self, target_id, message):
        
        if not self.connected:
            return False

        if self.crypto and self.peer_public_key:
            encrypted = self.crypto.encrypt_message(message)
            message_data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': True,
                'data': encrypted.hex()
            }
        else:

            message_data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': False,
                'data': json.dumps(message)
            }

        await self.websocket.send(json.dumps(message_data))
        return True

    async def receive_messages(self):
        
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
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
                                continue
                        else:
                            message_content = json.loads(raw_data)

                        if message_content.get('type') == 'key_exchange':
                            await self.process_key_exchange(from_id, message_content)

                            await self.exchange_keys(from_id)
                            continue

                        await self.handle_master_message(from_id, message_content)

                    elif msg_type == 'peer_disconnected':
                        peer_id = data.get('peer_id')
                        print(f"👤 主人已断开连接: {peer_id}")
                        self.master_id = None
                        self.peer_public_key = None

                    elif msg_type == 'pong':
                        pass

                except json.JSONDecodeError:
                    print(f"Invalid message: {message}")

        except websockets.exceptions.ConnectionClosed:
            self.connected = False
            print("❌ 与中继服务器断开连接")

    async def handle_master_message(self, from_id, message):
        
        msg_type = message.get('type')

        if msg_type == 'command':

            command_text = message.get('text')
            print(f"👤 收到主人命令: {command_text}")

            result = await self.execute_command(command_text)

            await self.send_result(from_id, result)

    async def execute_command(self, command_text):
        

        from dog.core import DogCore
        from dog.dog import DogAgentDog
        from master.commands import Command

        dog = DogAgentDog('temp_config.json')
        core = DogCore(dog)

        cmd = Command(command_text)
        result = core.execute(cmd)

        dog.stop()
        return result

    async def send_result(self, target_id, result):
        
        message = {
            'type': 'result',
            'result': result
        }

        return await self.relay_message(target_id, message)

    async def ping(self):
        
        if self.connected:
            await self.websocket.send(json.dumps({'type': 'ping'}))

    async def disconnect(self):
        
        if self.websocket:
            await self.websocket.close()
        self.connected = False

    def run_async(self, coro):
        
        if self.loop is None:
            self.loop = asyncio.new_event_loop()
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()

        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result(timeout=30)

    def _run_loop(self):
        
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def stop(self):
        
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
            if self.thread:
                self.thread.join(timeout=5)
