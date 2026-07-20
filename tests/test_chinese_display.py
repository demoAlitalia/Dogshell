#!/usr/bin/env python3
"""测试中文显示是否正常"""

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


def main():
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import CommandBuilder, Command

    print("=" * 60)
    print("🐕 DogAgent 中文显示测试")
    print("=" * 60)
    print()

    # 创建狗狗端
    dog = DogAgentDog('test_chinese_dog.json')
    core = DogCore(dog)
    builder = CommandBuilder()

    # 测试中文指令和输出
    test_cases = [
        ("坐下", "L1"),
        ("叫一声", "L1"),
        ("趴下", "L1"),
        ("握手", "L1"),
        ("转圈", "L1"),
        ("站起", "L1"),
        ("运行 echo 今天天气真好", "L2"),
        ("运行 echo 你好世界", "L2"),
        ("运行 echo DogAgent 忠诚伙伴", "L2"),
        ("运行 dir", "L2"),
        ("整理", "L3"),
        ("分析", "L3"),
        ("巡逻", "L4"),
    ]

    print("【指令执行测试】")
    print("-" * 60)
    for cmd_text, level in test_cases:
        cmd = builder.build(cmd_text)
        result = core.execute(cmd)
        print(f"  主人: {cmd_text}")
        print(f"  狗狗: {result}")
        print()

    # 测试 TCP 通信中的中文
    print("【TCP 通信中文测试】")
    print("-" * 60)

    port = find_free_port()
    
    def dog_server():
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('127.0.0.1', port))
        server.listen(1)
        server.settimeout(10)

        conn, addr = server.accept()

        # 读取命令
        header = conn.recv(8)
        if len(header) >= 8:
            _, length = struct.unpack('!II', header)
            data = b''
            while len(data) < length:
                chunk = conn.recv(length - len(data))
                if not chunk:
                    break
                data += chunk

            if data:
                cmd_data = json.loads(data.decode())
                cmd = Command(cmd_data['text'], cmd_data.get('level'))
                result = core.execute(cmd)

                # 发送结果
                result_bytes = result.encode('utf-8')
                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                conn.sendall(result_header + result_bytes)

        conn.close()
        server.close()

    # 启动狗狗服务
    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    # 主人端连接
    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))

        # 发送中文命令
        chinese_cmds = [
            ("坐下", 1),
            ("叫一声", 1),
            ("运行 echo 你好，我是狗狗！", 2),
            ("运行 echo 今天天气真好，适合出去玩", 2),
            ("status", 1),
        ]

        for cmd_text, cmd_level in chinese_cmds:
            cmd = {
                'id': f'test-{cmd_text}',
                'text': cmd_text,
                'level': cmd_level,
                'created_at': time.time()
            }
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
                print(f"  主人发送: {cmd_text}")
                print(f"  狗狗回复: {result_text}")
                print()

        master.close()
    except Exception as e:
        print(f"  连接错误: {e}")

    dog_thread.join(timeout=3)
    dog.stop()

    if os.path.exists('test_chinese_dog.json'):
        os.remove('test_chinese_dog.json')

    print("=" * 60)
    print("✅ 中文显示测试完成")
    print("=" * 60)


if __name__ == '__main__':
    main()
