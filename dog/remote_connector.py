#!/usr/bin/env python3
"""
DogAgent Dog - 远程加密连接器
支持通过中继服务器进行跨网络加密通信
"""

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
    """远程加密连接器 - 通过中继服务器进行加密通信"""

    def __init__(self, config):
        self.config = config
        self.relay_url = config.get('relay_url', 'ws://localhost:8765')
        self.client_id = None
        self.auth_token = None
        self.pairing_code = None

        # 加密相关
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
        """连接到中继服务器"""
        try:
            self.websocket = await websockets.connect(self.relay_url)
            self.connected = True
            print(f"✅ 已连接到中继服务器: {self.relay_url}")

            # 初始化加密
            if self.encryption_enabled:
                self.key_exchange = KeyExchange()
                self.crypto = self.key_exchange.get_crypto()
                print(f"🔑 加密模块已初始化")

            # 启动消息接收
            asyncio.create_task(self.receive_messages())

            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False

    async def register(self, role='dog', pairing_code=None):
        """注册到中继服务器"""
        if not self.connected:
            return False

        message = {
            'type': 'register',
            'role': role,
            'pairing_code': pairing_code
        }

        await self.websocket.send(json.dumps(message))

        # 等待响应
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
        """认证"""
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
        """与对方交换公钥"""
        if not self.encryption_enabled or not self.key_exchange:
            return False

        # 发送公钥
        my_public = self.key_exchange.get_public_key()
        await self.relay_message(target_id, {
            'type': 'key_exchange',
            'public_key': my_public.hex()
        })

        print(f"🔑 已发送公钥给 {target_id}")
        return True

    async def process_key_exchange(self, from_id, message):
        """处理密钥交换"""
        peer_public_hex = message.get('public_key')
        if not peer_public_hex:
            return False

        peer_public = bytes.fromhex(peer_public_hex)
        self.peer_public_key = peer_public
        self.master_id = from_id

        # 派生共享密钥
        if self.key_exchange:
            self.key_exchange.process_peer_key(peer_public)
            print(f"🔒 已与 {from_id} 建立加密通道")
            return True

        return False

    async def relay_message(self, target_id, message):
        """通过中继发送加密消息"""
        if not self.connected:
            return False

        # 如果启用加密且已交换密钥，加密消息
        if self.crypto and self.peer_public_key:
            encrypted = self.crypto.encrypt_message(message)
            message_data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': True,
                'data': encrypted.hex()
            }
        else:
            # 未加密或未交换密钥，明文发送
            message_data = {
                'type': 'relay',
                'target_id': target_id,
                'encrypted': False,
                'data': json.dumps(message)
            }

        await self.websocket.send(json.dumps(message_data))
        return True

    async def receive_messages(self):
        """接收消息"""
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    msg_type = data.get('type')

                    if msg_type == 'relay':
                        # 处理中继消息
                        from_id = data.get('from_id')
                        is_encrypted = data.get('encrypted', False)
                        raw_data = data.get('data', '')

                        # 解密消息
                        if is_encrypted and self.crypto:
                            try:
                                encrypted_bytes = bytes.fromhex(raw_data)
                                message_content = self.crypto.decrypt_message(encrypted_bytes)
                            except Exception as e:
                                print(f"❌ 解密失败: {e}")
                                continue
                        else:
                            message_content = json.loads(raw_data)

                        # 处理密钥交换
                        if message_content.get('type') == 'key_exchange':
                            await self.process_key_exchange(from_id, message_content)
                            # 自动发送自己的公钥
                            await self.exchange_keys(from_id)
                            continue

                        # 处理来自主人的消息
                        await self.handle_master_message(from_id, message_content)

                    elif msg_type == 'peer_disconnected':
                        peer_id = data.get('peer_id')
                        print(f"👤 主人已断开连接: {peer_id}")
                        self.master_id = None
                        self.peer_public_key = None

                    elif msg_type == 'pong':
                        pass  # 心跳响应

                except json.JSONDecodeError:
                    print(f"Invalid message: {message}")

        except websockets.exceptions.ConnectionClosed:
            self.connected = False
            print("❌ 与中继服务器断开连接")

    async def handle_master_message(self, from_id, message):
        """处理来自主人的消息"""
        msg_type = message.get('type')

        if msg_type == 'command':
            # 执行命令
            command_text = message.get('text')
            print(f"👤 收到主人命令: {command_text}")

            # 执行命令并返回结果
            result = await self.execute_command(command_text)

            # 发送加密结果
            await self.send_result(from_id, result)

    async def execute_command(self, command_text):
        """执行命令"""
        # 导入命令执行模块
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
        """发送加密结果"""
        message = {
            'type': 'result',
            'result': result
        }

        return await self.relay_message(target_id, message)

    async def ping(self):
        """发送心跳"""
        if self.connected:
            await self.websocket.send(json.dumps({'type': 'ping'}))

    async def disconnect(self):
        """断开连接"""
        if self.websocket:
            await self.websocket.close()
        self.connected = False

    def run_async(self, coro):
        """在事件循环中运行协程"""
        if self.loop is None:
            self.loop = asyncio.new_event_loop()
            self.thread = threading.Thread(target=self._run_loop, daemon=True)
            self.thread.start()

        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result(timeout=30)

    def _run_loop(self):
        """运行事件循环"""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def stop(self):
        """停止"""
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
            if self.thread:
                self.thread.join(timeout=5)
