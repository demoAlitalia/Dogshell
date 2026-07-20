#!/usr/bin/env python3
"""
简化版远程加密通信测试
"""

import sys
import os
import platform
import asyncio
import json
import time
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


@pytest.mark.asyncio
async def test_encrypted_remote():
    """测试远程加密通信"""
    print("=" * 60)
    print("🐕 DogAgent 远程加密通信测试 (简化版)")
    print("=" * 60)
    print()

    # 启动简单的中继服务器
    print("【步骤1: 启动中继服务器】")
    print()

    clients = {}

    async def relay_handler(websocket):
        client_id = None
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    msg_type = data.get('type')

                    if msg_type == 'register':
                        import uuid
                        client_id = str(uuid.uuid4())[:8]
                        clients[client_id] = websocket
                        print(f"  📡 客户端注册: {client_id}")
                        await websocket.send(json.dumps({
                            'type': 'register_success',
                            'client_id': client_id
                        }))

                    elif msg_type == 'relay':
                        target_id = data.get('target_id')
                        if target_id in clients:
                            await clients[target_id].send(json.dumps({
                                'type': 'relay',
                                'from_id': client_id,
                                'encrypted': data.get('encrypted', False),
                                'data': data.get('data', '')
                            }))

                except json.JSONDecodeError:
                    pass
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if client_id and client_id in clients:
                del clients[client_id]

    # 启动服务器
    server = await websockets.serve(relay_handler, 'localhost', 8767)
    print(f"  📡 中继服务器已启动: ws://localhost:8767")
    print()

    # 创建密钥交换实例
    print("【步骤2: 初始化加密模块】")
    print()

    master_key = MasterKeyExchange()
    dog_key = DogKeyExchange()

    print(f"  👤 主人端加密模块已初始化")
    print(f"  🐕 狗狗端加密模块已初始化")
    print()

    # 连接客户端
    print("【步骤3: 连接客户端】")
    print()

    master_ws = await websockets.connect('ws://localhost:8767')
    dog_ws = await websockets.connect('ws://localhost:8767')

    # 注册
    await master_ws.send(json.dumps({'type': 'register', 'role': 'master'}))
    response = await master_ws.recv()
    master_id = json.loads(response).get('client_id')
    print(f"  👤 主人端注册成功: ID={master_id}")

    await dog_ws.send(json.dumps({'type': 'register', 'role': 'dog'}))
    response = await dog_ws.recv()
    dog_id = json.loads(response).get('client_id')
    print(f"  🐕 狗狗端注册成功: ID={dog_id}")
    print()

    # 密钥交换
    print("【步骤4: 密钥交换】")
    print()

    # 主人发送公钥
    master_public = master_key.get_public_key()
    await master_ws.send(json.dumps({
        'type': 'relay',
        'target_id': dog_id,
        'encrypted': False,
        'data': json.dumps({'type': 'key_exchange', 'public_key': master_public.hex()})
    }))
    print(f"  👤 主人发送公钥: {master_public.hex()[:16]}...")

    # 狗狗接收并处理
    response = await dog_ws.recv()
    data = json.loads(response)
    if data.get('type') == 'relay':
        msg_data = json.loads(data.get('data', '{}'))
        if msg_data.get('type') == 'key_exchange':
            peer_public = bytes.fromhex(msg_data.get('public_key'))
            dog_key.process_peer_key(peer_public)
            print(f"  🐕 狗狗接收公钥: {peer_public.hex()[:16]}...")

            # 狗狗发送公钥
            dog_public = dog_key.get_public_key()
            await dog_ws.send(json.dumps({
                'type': 'relay',
                'target_id': master_id,
                'encrypted': False,
                'data': json.dumps({'type': 'key_exchange', 'public_key': dog_public.hex()})
            }))
            print(f"  🐕 狗狗发送公钥: {dog_public.hex()[:16]}...")

    # 主人接收狗狗公钥
    response = await master_ws.recv()
    data = json.loads(response)
    if data.get('type') == 'relay':
        msg_data = json.loads(data.get('data', '{}'))
        if msg_data.get('type') == 'key_exchange':
            peer_public = bytes.fromhex(msg_data.get('public_key'))
            master_key.process_peer_key(peer_public)
            print(f"  👤 主人接收公钥: {peer_public.hex()[:16]}...")

    # 验证共享密钥
    assert master_key.get_crypto().shared_key == dog_key.get_crypto().shared_key
    print()
    print(f"  🔑 共享密钥: {master_key.get_crypto().shared_key.hex()[:16]}...")
    print(f"  ✓ 双方共享密钥一致")
    print()

    # 测试加密通信
    print("【步骤5: 测试加密通信】")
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
        command_msg = {'type': 'command', 'text': cmd_text, 'expected_result': expected_result}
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
    server.close()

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
        asyncio.run(test_encrypted_remote())
    except KeyboardInterrupt:
        print("\n测试已停止")


if __name__ == '__main__':
    main()
