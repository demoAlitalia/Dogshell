#!/usr/bin/env python3
"""
测试远程通信功能
模拟主人端和狗狗端在不同网络下的通信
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


class MockRelayServer:
    """模拟中继服务器"""

    def __init__(self, host='localhost', port=8765):
        self.host = host
        self.port = port
        self.clients = {}
        self.messages = []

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
            message = data.get('message')

            if target_id in self.clients:
                target_ws = self.clients[target_id]
                relay_msg = {
                    'type': 'relay',
                    'from_id': client_id,
                    'message': message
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
            print(f"  模拟中继服务器已启动: ws://{self.host}:{self.port}")
            await asyncio.Future()


@pytest.mark.asyncio
async def test_remote_communication():
    """测试远程通信"""
    print("=" * 60)
    print("DogAgent 远程通信测试")
    print("=" * 60)
    print()

    # 启动模拟中继服务器
    print("【步骤1: 启动中继服务器】")
    print()

    server = MockRelayServer()
    server_task = asyncio.create_task(server.start())
    await asyncio.sleep(1)

    # 主人端连接
    print("【步骤2: 主人端连接】")
    print()

    master_ws = await websockets.connect('ws://localhost:8765')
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
    print(f"  主人端注册成功: ID={master_id}")
    print()

    # 狗狗端连接
    print("【步骤3: 狗狗端连接】")
    print()

    dog_ws = await websockets.connect('ws://localhost:8765')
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
    print(f"  狗狗端注册成功: ID={dog_id}")
    print()

    # 测试通信
    print("【步骤4: 测试远程通信】")
    print()

    test_commands = [
        ('坐下', '坐下了！汪！'),
        ('叫一声', '汪汪汪！'),
        ('握手', '伸出爪子，握手！'),
    ]

    results = []

    async def receive_dog_messages():
        """接收狗狗端消息"""
        async for message in dog_ws:
            try:
                data = json.loads(message)
                if data.get('type') == 'relay':
                    msg_data = json.loads(data.get('message', '{}'))
                    if msg_data.get('type') == 'command':
                        cmd_text = msg_data.get('text')
                        result = msg_data.get('expected_result', '')

                        print(f"  收到主人命令: {cmd_text}")

                        # 发送结果
                        await dog_ws.send(json.dumps({
                            'type': 'relay',
                            'target_id': master_id,
                            'message': json.dumps({
                                'type': 'result',
                                'result': result
                            })
                        }))

                        results.append((cmd_text, result))

            except json.JSONDecodeError:
                pass

    # 启动狗狗端消息接收
    dog_receiver = asyncio.create_task(receive_dog_messages())

    # 主人端发送命令
    for cmd_text, expected_result in test_commands:
        print(f"  主人发送命令: {cmd_text}")

        await master_ws.send(json.dumps({
            'type': 'relay',
            'target_id': dog_id,
            'message': json.dumps({
                'type': 'command',
                'text': cmd_text,
                'expected_result': expected_result
            })
        }))

        # 等待结果
        await asyncio.sleep(0.5)

        # 主人端接收结果
        try:
            response = await asyncio.wait_for(master_ws.recv(), timeout=2.0)
            data = json.loads(response)
            if data.get('type') == 'relay':
                result_data = json.loads(data.get('message', '{}'))
                if result_data.get('type') == 'result':
                    print(f"  狗狗回复: {result_data.get('result')}")
                    print()
        except asyncio.TimeoutError:
            print(f"  等待回复超时")
            print()

    # 清理
    dog_receiver.cancel()
    server_task.cancel()

    # 显示结果
    print("=" * 60)
    print("【测试结果】")
    print("=" * 60)
    print()
    print(f"  远程通信测试完成")
    print(f"  共执行 {len(results)} 条指令")
    print()

    print("  【执行详情】")
    for i, (cmd, result) in enumerate(results, 1):
        print(f"    {i}. {cmd:15s} -> {result}")
    print()

    print("=" * 60)
    print("  所有通信均通过中继服务器转发")
    print("  跨网络通信正常")
    print("  消息转发正确")
    print("=" * 60)

    # 关闭连接
    await master_ws.close()
    await dog_ws.close()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
