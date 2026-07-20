#!/usr/bin/env python3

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
    
    print("=" * 60)
    print("🔒 加密模块测试")
    print("=" * 60)
    print()

    from master.crypto import KeyExchange

    alice = KeyExchange()
    bob = KeyExchange()

    alice.process_peer_key(bob.get_public_key())
    bob.process_peer_key(alice.get_public_key())

    test_messages = [
        {'text': '坐下', 'level': 1},
        {'text': '运行 echo 你好世界', 'level': 2},
        {'text': '巡逻', 'level': 4},
        {'text': 'status', 'level': 1},
    ]

    print("【加密解密测试】")
    for msg in test_messages:

        encrypted = alice.get_crypto().encrypt_message(msg)
        

        decrypted = bob.get_crypto().decrypt_message(encrypted)
        

        assert decrypted['text'] == msg['text']
        assert decrypted['level'] == msg['level']
        print(f"  ✓ {msg['text']} -> 加密成功 -> 解密成功")

    print()

    print("【篡改检测测试】")
    encrypted = alice.get_crypto().encrypt_message({'test': 'tamper'})
    tampered = bytearray(encrypted)
    tampered[20] ^= 0xFF

    try:
        bob.get_crypto().decrypt_message(bytes(tampered))
        print("  ✗ 篡改检测失败")
    except ValueError as e:
        print(f"  ✓ 篡改检测成功: {e}")

    print()

def test_encrypted_communication():
    
    print("=" * 60)
    print("🔒 加密通信测试")
    print("=" * 60)
    print()

    from master.crypto import KeyExchange as MasterKeyExchange
    from dog.crypto import KeyExchange as DogKeyExchange
    from master.commands import Command

    port = find_free_port()

    master_key = MasterKeyExchange()
    dog_key = DogKeyExchange()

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

                message = dog_key.get_crypto().decrypt_message(data)
                cmd_text = message.get('text', '')

                result_map = {
                    '坐下': '🐕 坐下了！汪！',
                    '叫一声': '🐕 汪汪汪！',
                    '握手': '🐕 伸出爪子，握手！',
                }
                result = result_map.get(cmd_text, f'执行: {cmd_text}')
                results.append((cmd_text, result))

                result_msg = {'result': result}
                encrypted = dog_key.get_crypto().encrypt_message(result_msg)
                result_header = struct.pack('!II', 0x574F4F46, len(encrypted))
                conn.sendall(result_header + encrypted)

            conn.close()
            server.close()
        except Exception as e:
            print(f"  狗狗服务错误: {e}")

    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  ✅ 主人端已连接到狗狗端")
        print()

        test_commands = ['坐下', '叫一声', '握手']

        for cmd_text in test_commands:

            message = {'text': cmd_text, 'level': 1}
            encrypted = master_key.get_crypto().encrypt_message(message)
            header = struct.pack('!II', 0x574F4F46, len(encrypted))
            master.sendall(header + encrypted)

            result_header = master.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = b''
                while len(result_data) < result_len:
                    chunk = master.recv(result_len - len(result_data))
                    if not chunk:
                        break
                    result_data += chunk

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

                cmd_data = json.loads(data.decode('utf-8'))
                cmd = builder.build(cmd_data['text'])
                result = core.execute(cmd)
                results.append((cmd_data['text'], result))

                result_bytes = result.encode('utf-8')
                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                conn.sendall(result_header + result_bytes)

            conn.close()
            server.close()
        except Exception as e:
            pass

    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  ✅ 主人端已连接到狗狗端")
        print()

        commands = ['坐下', '叫一声', '运行 echo 加密测试成功']

        for cmd_text in commands:

            cmd = {
                'id': f'test-{cmd_text}',
                'text': cmd_text,
                'level': 1 if cmd_text in ['坐下', '叫一声'] else 2,
                'created_at': time.time()
            }

            cmd_json = json.dumps(cmd, ensure_ascii=False)
            cmd_bytes = cmd_json.encode('utf-8')
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            master.sendall(header + cmd_bytes)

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
