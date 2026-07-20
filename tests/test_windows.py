#!/usr/bin/env python3

import sys
import os
import json
import time
import socket
import struct
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

def test_master_components():
    
    from master.commands import CommandBuilder, Command
    from master.config import MasterConfig

    builder = CommandBuilder()

    commands = [
        ('坐下', 1),
        ('查看文件', 2),
        ('整理桌面', 3),
        ('巡逻', 4),
    ]

    for text, expected_level in commands:
        cmd = builder.build(text)
        assert cmd.level == expected_level, f"{text} should be level {expected_level}"
        print(f"  OK: {text} -> L{cmd.level}")

    config = MasterConfig('test_master_config.json')
    assert config.get('mode') == 'auto'
    assert config.get('lan_port') == 17720
    assert config.get('tcp_port') == 17721
    print("  OK: Config loaded")

    if os.path.exists('test_master_config.json'):
        os.remove('test_master_config.json')

def test_dog_components():
    
    from dog.core import DogCore
    from dog.config import DogConfig

    config = DogConfig('test_dog_config.json')
    assert config.dog_id is not None
    assert config.get('mode') == 'auto'
    print("  OK: Dog config loaded")

    if os.path.exists('test_dog_config.json'):
        os.remove('test_dog_config.json')

def test_udp_broadcast():
    
    try:

        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        receiver.bind(('', 0))
        port = receiver.getsockname()[1]
        receiver.settimeout(2)

        magic = 0x574F4F46
        test_id = b'\x01' * 16
        msg = struct.pack('!I16sBBH', magic, test_id, 1, 0, 17721)

        sender.sendto(msg, ('127.0.0.1', port))

        data, addr = receiver.recvfrom(1024)
        assert len(data) == 24
        assert data[:4] == b'WOOF'

        sender.close()
        receiver.close()

        print("  OK: UDP broadcast works")

    except Exception as e:
        print(f"  FAIL: UDP broadcast: {e}")
        raise

def test_tcp_connection():
    
    try:

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('127.0.0.1', 0))
        port = server.getsockname()[1]
        server.listen(1)
        server.settimeout(2)

        received = []

        def accept_thread():
            try:
                conn, addr = server.accept()
                data = conn.recv(1024)
                received.append(data)
                conn.sendall(b'OK')
                conn.close()
            except:
                pass

        t = threading.Thread(target=accept_thread)
        t.start()

        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', port))

        magic = 0x574F4F46
        payload = b'Hello Dog!'
        header = struct.pack('!II', magic, len(payload))
        client.sendall(header + payload)

        response = client.recv(1024)
        assert response == b'OK'

        client.close()
        t.join(timeout=3)
        server.close()

        print("  OK: TCP connection works")

    except Exception as e:
        print(f"  FAIL: TCP connection: {e}")
        raise

def test_command_serialization():
    
    from master.commands import Command

    cmd = Command("测试命令", level=2)
    serialized = cmd.serialize()

    data = json.loads(serialized)
    assert data['text'] == '测试命令'
    assert data['level'] == 2
    assert 'id' in data
    assert 'created_at' in data

    cmd2 = Command.deserialize(serialized)
    assert cmd2.text == cmd.text
    assert cmd2.level == cmd.level
    assert cmd2.id == cmd.id

    print("  OK: Command serialization")

def test_protocol_constants():
    
    magic = 0x574F4F46
    assert struct.pack('!I', magic) == b'WOOF'

    msg_id = 0x12345678
    payload_len = 1024
    msg_type = 0x20

    header = struct.pack('!IIIBBH', magic, msg_id, payload_len, msg_type, 0, 0)
    assert len(header) == 16

    parsed = struct.unpack('!IIIBBH', header)
    assert parsed[0] == magic
    assert parsed[1] == msg_id
    assert parsed[2] == payload_len
    assert parsed[3] == msg_type

    print("  OK: Protocol constants")

def test_network_interfaces():
    
    hostname = socket.gethostname()
    local_ip = socket.gethostbyname(hostname)
    print(f"  OK: Hostname={hostname}, IP={local_ip}")

def main():
    print("=" * 50)
    print("DogAgent Windows Integration Test")
    print("=" * 50)
    print()

    tests = [
        ("Protocol Constants", test_protocol_constants),
        ("Command Serialization", test_command_serialization),
        ("Master Components", test_master_components),
        ("Dog Components", test_dog_components),
        ("Network Interfaces", test_network_interfaces),
        ("UDP Broadcast", test_udp_broadcast),
        ("TCP Connection", test_tcp_connection),
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        print(f"[TEST] {name}")
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ERROR: {e}")
            failed += 1
        print()

    print("=" * 50)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 50)

    return failed == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
