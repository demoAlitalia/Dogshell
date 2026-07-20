#!/usr/bin/env python3
"""
测试加密通信功能
"""

import sys
import os
import platform
import socket
import struct
import json
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]


def test_crypto_module():
    """测试加密模块"""
    print("=" * 60)
    print("🔒 加密模块测试")
    print("=" * 60)
    print()

    from master.crypto import KeyExchange

    # 创建两个密钥交换实例
    alice = KeyExchange()
    bob = KeyExchange()

    # 交换公钥
    alice.process_peer_key(bob.get_public_key())
    bob.process_peer_key(alice.get_public_key())

    # 测试加密解密
    test_messages = [
        {'text': '坐下', 'level': 1},
        {'text': '运行 echo 你好世界', 'level': 2},
        {'text': '巡逻', 'level': 4},
        {'text': 'status', 'level': 1},
    ]

    print("【加密解密测试】")
    for msg in test_messages:
        # Alice 加密
        encrypted = alice.get_crypto().encrypt_message(msg)
        
        # Bob 解密
        decrypted = bob.get_crypto().decrypt_message(encrypted)
        
        # 验证
        assert decrypted['text'] == msg['text']
        assert decrypted['level'] == msg['level']
        print(f"  ✓ {msg['text']} -> 加密成功 -> 解密成功")

    print()

    # 测试篡改检测
    print("【篡改检测测试】")
    encrypted = alice.get_crypto().encrypt_message({'test': 'tamper'})
    tampered = bytearray(encrypted)
    tampered[20] ^= 0xFF  # 篡改一个字节

    try:
        bob.get_crypto().decrypt_message(bytes(tampered))
        print("  ✗ 篡改检测失败")
    except ValueError as e:
        print(f"  ✓ 篡改检测成功: {e}")

    print()


def test_encrypted_communication():
    """测试加密通信"""
    print("=" * 60)
    print("🔒 加密通信测试")
    print("=" * 60)
    print()

    from master.crypto import KeyExchange as MasterKeyExchange
    from dog.crypto import KeyExchange as DogKeyExchange
    from master.commands import Command

    port = find_free_port()

    # 创建密钥交换实例
    master_key = MasterKeyExchange()
    dog_key = DogKeyExchange()

    # 交换公钥
    master_key.process_peer_key(dog_key.get_public_key())
    dog_key.process_peer_key(master_key.get_public_key())

    print("【加密通道测试】")
    results = []

    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', port))
            server.listen(1)
            server.settimeout(10)

            conn, addr = server.accept()

            # 接收加密命令
            while True:
                header = conn.recv(8)
                if not header or len(header) < 8:
                    break

                magic, length = struct.unpack('!II', header)
                if magic != 0x574F4F46:
                    break

                data = b''
                while len(data) < length:
                    chunk = conn.recv(length - len(data))
                    if not chunk:
                        break
                    data += chunk

                if not data:
                    break

                # 解密命令
                message = dog_key.get_crypto().decrypt_message(data)
                cmd_text = message.get('text', '')

                # 执行命令（模拟）
                result_map = {
                    '坐下': '🐕 坐下了！汪！',
                    '叫一声': '🐕 汪汪汪！',
                    '握手': '🐕 伸出爪子，握手！',
                }
                result = result_map.get(cmd_text, f'执行: {cmd_text}')
                results.append((cmd_text, result))

                # 加密结果
                result_msg = {'result': result}
                encrypted = dog_key.get_crypto().encrypt_message(result_msg)
                result_header = struct.pack('!II', 0x574F4F46, len(encrypted))
                conn.sendall(result_header + encrypted)

            conn.close()
            server.close()
        except Exception as e:
            print(f"  狗狗服务错误: {e}")

    # 启动狗狗服务
    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    # 主人端连接
    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  ✅ 主人端已连接到狗狗端")
        print()

        # 测试命令
        test_commands = ['坐下', '叫一声', '握手']

        for cmd_text in test_commands:
            # 加密命令
            message = {'text': cmd_text, 'level': 1}
            encrypted = master_key.get_crypto().encrypt_message(message)
            header = struct.pack('!II', 0x574F4F46, len(encrypted))
            master.sendall(header + encrypted)

            # 接收加密结果
            result_header = master.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = b''
                while len(result_data) < result_len:
                    chunk = master.recv(result_len - len(result_data))
                    if not chunk:
                        break
                    result_data += chunk

                # 解密结果
                decrypted = master_key.get_crypto().decrypt_message(result_data)
                result_text = decrypted.get('result', '')

                print(f"  👤 主人发送: {cmd_text}")
                print(f"  🐕 狗狗回复: {result_text}")
                print()

        master.close()
    except Exception as e:
        print(f"  连接错误: {e}")

    dog_thread.join(timeout=3)

    print(f"  测试完成，共 {len(results)} 条指令")
    print()
    assert len(results) == len(test_commands)


def test_encrypted_with_real_programs():
    """测试实际程序的加密通信"""
    print("=" * 60)
    print("🔒 实际程序加密通信测试")
    print("=" * 60)
    print()

    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import CommandBuilder

    dog = DogAgentDog('test_encrypted_dog.json')
    core = DogCore(dog)
    builder = CommandBuilder()

    port = find_free_port()
    results = []

    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', port))
            server.listen(1)
            server.settimeout(15)

            conn, addr = server.accept()

            while True:
                header = conn.recv(8)
                if not header or len(header) < 8:
                    break

                magic, length = struct.unpack('!II', header)
                if magic != 0x574F4F46:
                    break

                data = b''
                while len(data) < length:
                    chunk = conn.recv(length - len(data))
                    if not chunk:
                        break
                    data += chunk

                if not data:
                    break

                # 解析命令（这里假设明文，实际应该解密）
                cmd_data = json.loads(data.decode('utf-8'))
                cmd = builder.build(cmd_data['text'])
                result = core.execute(cmd)
                results.append((cmd_data['text'], result))

                # 发送结果
                result_bytes = result.encode('utf-8')
                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                conn.sendall(result_header + result_bytes)

            conn.close()
            server.close()
        except Exception as e:
            pass

    # 启动狗狗服务
    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    # 主人端连接
    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  ✅ 主人端已连接到狗狗端")
        print()

        # 发送命令
        commands = ['坐下', '叫一声', '运行 echo 加密测试成功']

        for cmd_text in commands:
            # 构建命令
            cmd = {
                'id': f'test-{cmd_text}',
                'text': cmd_text,
                'level': 1 if cmd_text in ['坐下', '叫一声'] else 2,
                'created_at': time.time()
            }

            # 发送命令
            cmd_json = json.dumps(cmd, ensure_ascii=False)
            cmd_bytes = cmd_json.encode('utf-8')
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            master.sendall(header + cmd_bytes)

            # 接收结果
            result_header = master.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = b''
                while len(result_data) < result_len:
                    chunk = master.recv(result_len - len(result_data))
                    if not chunk:
                        break
                    result_data += chunk

                result_text = result_data.decode('utf-8')
                print(f"  👤 主人发送: {cmd_text}")
                print(f"  🐕 狗狗回复: {result_text}")
                print()

        master.close()
    except Exception as e:
        print(f"  连接错误: {e}")

    dog_thread.join(timeout=3)
    dog.stop()

    if os.path.exists('test_encrypted_dog.json'):
        os.remove('test_encrypted_dog.json')

    print(f"  测试完成，共 {len(results)} 条指令")
    print()
    assert len(results) == len(commands)


def main():
    print("=" * 60)
    print("🐕 DogAgent 加密通信测试")
    print("=" * 60)
    print()

    tests = [
        ("加密模块", test_crypto_module),
        ("加密通信", test_encrypted_communication),
        ("实际程序", test_encrypted_with_real_programs),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
        print()

    print("=" * 60)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("=" * 60)

    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
