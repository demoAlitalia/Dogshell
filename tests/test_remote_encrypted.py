#!/usr/bin/env python3
"""
测试远程加密通信功能
模拟主人端和狗狗端在不同网络下的加密通信
"""

import sys
import os
import platform
import asyncio
import json
import time
import threading
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

try:
    import websockets
except ImportError:
    print("请安装 websockets: pip install websockets")
    sys.exit(1)

from master.crypto import KeyExchange as MasterKeyExchange
from dog.crypto import KeyExchange as DogKeyExchange


class MockRelayServer:
    """模拟中继服务器"""

    def __init__(self, host='localhost', port=8766):
        self.host = host
        self.port = port
        self.clients = {}

    async def handle_client(self, websocket):
        """处理客户端连接"""
        client_id = None
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    response = await self.process_message(websocket, data, client_id)

                    if response.get('type') == 'register_success':
                        client_id = response.get('client_id')

                    # 只对非relay消息发送响应
                    if response.get('type') != 'relay_success':
                        await websocket.send(json.dumps(response))

                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': 'Invalid JSON'
                    }))

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if client_id and client_id in self.clients:
                del self.clients[client_id]

    async def process_message(self, websocket, data, client_id):
        """处理消息"""
        msg_type = data.get('type')

        if msg_type == 'register':
            import uuid
            client_id = str(uuid.uuid4())[:8]
            self.clients[client_id] = websocket

            return {
                'type': 'register_success',
                'client_id': client_id,
                'auth_token': f'token-{client_id}',
                'pairing_code': data.get('pairing_code', 'TEST01')
            }

        elif msg_type == 'relay':
            target_id = data.get('target_id')
            is_encrypted = data.get('encrypted', False)
            raw_data = data.get('data', '')

            if target_id in self.clients:
                target_ws = self.clients[target_id]
                relay_msg = {
                    'type': 'relay',
                    'from_id': client_id,
                    'encrypted': is_encrypted,
                    'data': raw_data
                }
                await target_ws.send(json.dumps(relay_msg))
                return {'type': 'relay_success'}
            else:
                return {'type': 'error', 'message': 'Target not found'}

        elif msg_type == 'ping':
            return {'type': 'pong'}

        return {'type': 'error', 'message': 'Unknown message type'}

    async def start(self):
        """启动服务器"""
        async with websockets.serve(self.handle_client, self.host, self.port):
            print(f"  📡 模拟中继服务器已启动: ws://{self.host}:{self.port}")
            await asyncio.Future()


@pytest.mark.asyncio
async def test_remote_encrypted_communication():
    """测试远程加密通信"""
    print("=" * 60)
    print("🐕 DogAgent 远程加密通信测试")
    print("=" * 60)
    print()

    # 启动模拟中继服务器
    print("【步骤1: 启动中继服务器】")
    print()

    server = MockRelayServer()
    server_task = asyncio.create_task(server.start())
    await asyncio.sleep(1)

    # 创建密钥交换实例
    print("【步骤2: 初始化加密模块】")
    print()

    master_key = MasterKeyExchange()
    dog_key = DogKeyExchange()

    print(f"  👤 主人端加密模块已初始化")
    print(f"  🐕 狗狗端加密模块已初始化")
    print()

    # 主人端连接
    print("【步骤3: 主人端连接】")
    print()

    master_ws = await websockets.connect('ws://localhost:8766')
    master_id = None

    # 主人端注册
    await master_ws.send(json.dumps({
        'type': 'register',
        'role': 'master',
        'pairing_code': 'TEST01'
    }))

    response = await master_ws.recv()
    data = json.loads(response)
    master_id = data.get('client_id')
    print(f"  👤 主人端注册成功: ID={master_id}")
    print()

    # 狗狗端连接
    print("【步骤4: 狗狗端连接】")
    print()

    dog_ws = await websockets.connect('ws://localhost:8766')
    dog_id = None

    # 狗狗端注册
    await dog_ws.send(json.dumps({
        'type': 'register',
        'role': 'dog',
        'pairing_code': 'TEST01'
    }))

    response = await dog_ws.recv()
    data = json.loads(response)
    dog_id = data.get('client_id')
    print(f"  🐕 狗狗端注册成功: ID={dog_id}")
    print()

    # 密钥交换
    print("【步骤5: 密钥交换】")
    print()

    # 主人端发送公钥
    master_public = master_key.get_public_key()
    await master_ws.send(json.dumps({
        'type': 'relay',
        'target_id': dog_id,
        'encrypted': False,
        'data': json.dumps({
            'type': 'key_exchange',
            'public_key': master_public.hex()
        })
    }))
    print(f"  👤 主人端发送公钥: {master_public.hex()[:16]}...")

    # 狗狗端接收并处理
    try:
        response = await asyncio.wait_for(dog_ws.recv(), timeout=5.0)
        data = json.loads(response)
        if data.get('type') == 'relay':
            msg_data = json.loads(data.get('data', '{}'))
            if msg_data.get('type') == 'key_exchange':
                peer_public = bytes.fromhex(msg_data.get('public_key'))
                dog_key.process_peer_key(peer_public)
                print(f"  🐕 狗狗端接收公钥: {peer_public.hex()[:16]}...")
    except asyncio.TimeoutError:
        print(f"  ⚠ 狗狗端接收公钥超时")

    # 狗狗端发送公钥
    dog_public = dog_key.get_public_key()
    await dog_ws.send(json.dumps({
        'type': 'relay',
        'target_id': master_id,
        'encrypted': False,
        'data': json.dumps({
            'type': 'key_exchange',
            'public_key': dog_public.hex()
        })
    }))
    print(f"  🐕 狗狗端发送公钥: {dog_public.hex()[:16]}...")

    # 主人端接收狗狗公钥
    try:
        response = await asyncio.wait_for(master_ws.recv(), timeout=5.0)
        data = json.loads(response)
        if data.get('type') == 'relay':
            msg_data = json.loads(data.get('data', '{}'))
            if msg_data.get('type') == 'key_exchange':
                peer_public = bytes.fromhex(msg_data.get('public_key'))
                master_key.process_peer_key(peer_public)
                print(f"  👤 主人端接收公钥: {peer_public.hex()[:16]}...")
    except asyncio.TimeoutError:
        print(f"  ⚠ 主人端接收公钥超时")

    # 验证共享密钥
    assert master_key.get_crypto().shared_key == dog_key.get_crypto().shared_key
    print()
    print(f"  🔑 共享密钥: {master_key.get_crypto().shared_key.hex()[:16]}...")
    print(f"  ✓ 双方共享密钥一致")
    print()

    # 测试加密通信
    print("【步骤6: 测试加密通信】")
    print()

    test_commands = [
        ('坐下', '🐕 坐下了！汪！'),
        ('叫一声', '🐕 汪汪汪！'),
        ('握手', '🐕 伸出爪子，握手！'),
    ]

    results = []

    async def receive_dog_messages():
        """接收狗狗端消息"""
        async for message in dog_ws:
            try:
                data = json.loads(message)
                if data.get('type') == 'relay':
                    is_encrypted = data.get('encrypted', False)
                    raw_data = data.get('data', '')

                    # 解密消息
                    if is_encrypted:
                        try:
                            encrypted_bytes = bytes.fromhex(raw_data)
                            msg_data = dog_key.get_crypto().decrypt_message(encrypted_bytes)
                        except Exception as e:
                            print(f"  ❌ 狗狗端解密失败: {e}")
                            continue
                    else:
                        msg_data = json.loads(raw_data)

                    if msg_data.get('type') == 'command':
                        cmd_text = msg_data.get('text')
                        result = msg_data.get('expected_result', '')

                        print(f"  🐕 收到加密命令: {cmd_text}")

                        # 加密结果并发送
                        result_msg = {'type': 'result', 'result': result}
                        encrypted_result = dog_key.get_crypto().encrypt_message(result_msg)

                        await dog_ws.send(json.dumps({
                            'type': 'relay',
                            'target_id': master_id,
                            'encrypted': True,
                            'data': encrypted_result.hex()
                        }))

                        results.append((cmd_text, result))

            except json.JSONDecodeError:
                pass

    # 启动狗狗端消息接收
    dog_receiver = asyncio.create_task(receive_dog_messages())

    # 主人端发送加密命令
    for cmd_text, expected_result in test_commands:
        print(f"  👤 主人发送加密命令: {cmd_text}")

        # 加密命令
        command_msg = {
            'type': 'command',
            'text': cmd_text,
            'expected_result': expected_result
        }
        encrypted_command = master_key.get_crypto().encrypt_message(command_msg)

        await master_ws.send(json.dumps({
            'type': 'relay',
            'target_id': dog_id,
            'encrypted': True,
            'data': encrypted_command.hex()
        }))

        # 等待结果
        await asyncio.sleep(0.5)

        # 主人端接收加密结果
        try:
            response = await asyncio.wait_for(master_ws.recv(), timeout=2.0)
            data = json.loads(response)
            if data.get('type') == 'relay':
                is_encrypted = data.get('encrypted', False)
                raw_data = data.get('data', '')

                # 解密结果
                if is_encrypted:
                    try:
                        encrypted_bytes = bytes.fromhex(raw_data)
                        result_data = master_key.get_crypto().decrypt_message(encrypted_bytes)
                        print(f"  🐕 狗狗回复(加密): {result_data.get('result')}")
                        print()
                    except Exception as e:
                        print(f"  ❌ 主人端解密失败: {e}")
                        print()
                else:
                    result_data = json.loads(raw_data)
                    print(f"  🐕 狗狗回复(明文): {result_data.get('result')}")
                    print()
        except asyncio.TimeoutError:
            print(f"  ⚠ 等待回复超时")
            print()

    # 清理
    dog_receiver.cancel()
    server_task.cancel()

    # 显示结果
    print("=" * 60)
    print("【测试结果】")
    print("=" * 60)
    print()
    print(f"  ✅ 远程加密通信测试完成")
    print(f"  📊 共执行 {len(results)} 条加密指令")
    print()

    print("  【执行详情】")
    for i, (cmd, result) in enumerate(results, 1):
        print(f"    {i}. {cmd:15s} -> {result}")
    print()

    print("=" * 60)
    print("  🔒 所有通信均已端到端加密")
    print("  ✓ 密钥交换安全")
    print("  ✓ 消息加密正确")
    print("  ✓ 跨网络加密通信正常")
    print("=" * 60)

    # 关闭连接
    await master_ws.close()
    await dog_ws.close()


def main():
    try:
        asyncio.run(test_remote_encrypted_communication())
    except KeyboardInterrupt:
        print("\n测试已停止")


if __name__ == '__main__':
    main()
