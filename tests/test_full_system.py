#!/usr/bin/env python3
"""
Full System Integration Test for DogAgent
Tests complete master-dog communication flow
"""

import sys
import os
import time
import socket
import struct
import json
import threading
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from master.commands import CommandBuilder, Command
from master.connector import MasterConnector
from master.config import MasterConfig
from dog.dog import DogAgentDog
from dog.core import DogCore
from dog.connector import DogConnector
from dog.config import DogConfig


@pytest.fixture
def result():
    """Fixture providing TestResult instance"""
    class TestResult:
        def __init__(self):
            self.passed = 0
            self.failed = 0
            self.errors = []

        def ok(self, msg):
            self.passed += 1
            print(f"  OK: {msg}")

        def fail(self, msg, err=None):
            self.failed += 1
            self.errors.append((msg, err))
            print(f"  FAIL: {msg}")
            if err:
                print(f"        {err}")

        def summary(self):
            total = self.passed + self.failed
            print(f"\n{'='*50}")
            print(f"Results: {self.passed}/{total} passed, {self.failed} failed")
            if self.errors:
                print("\nFailed tests:")
                for msg, err in self.errors:
                    print(f"  - {msg}: {err}")
            print('='*50)
            return self.failed == 0

    return TestResult()


def test_master_dog_communication(result):
    """Test full master-dog communication via TCP"""
    print("\n[TEST] Master-Dog TCP Communication")

    # Create configs
    master_config = MasterConfig('test_full_master.json')
    dog_config = DogConfig('test_full_dog.json')

    # Start dog server
    dog = DogAgentDog('test_full_dog.json')
    dog_core = DogCore(dog)

    # Dog listens on a random port
    dog_port = 17800 + (os.getpid() % 1000)

    received_commands = []
    dog_results = []

    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', dog_port))
            server.listen(1)
            server.settimeout(10)

            conn, addr = server.accept()

            # Read commands
            while True:
                header = conn.recv(8)
                if not header:
                    break
                if len(header) < 8:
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

                if data:
                    cmd_data = json.loads(data.decode())
                    received_commands.append(cmd_data)

                    # Execute command
                    cmd = Command(cmd_data['text'], cmd_data.get('level'))
                    result_text = dog_core.execute(cmd)

                    # Send result
                    result_bytes = result_text.encode()
                    result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                    conn.sendall(result_header + result_bytes)

            conn.close()
            server.close()
        except Exception as e:
            print(f"  Dog server error: {e}")

    # Start dog server in background
    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)

    # Master connects
    try:
        master_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master_sock.connect(('127.0.0.1', dog_port))
        result.ok("Master connected to dog")

        # Send commands
        test_commands = [
            ('坐下', 1),
            ('叫一声', 1),
            ('运行 echo hello', 2),
        ]

        for cmd_text, cmd_level in test_commands:
            # Build command
            cmd = Command(cmd_text, cmd_level)
            cmd_json = cmd.serialize()
            cmd_bytes = cmd_json.encode()

            # Send
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            master_sock.sendall(header + cmd_bytes)

            # Receive result
            result_header = master_sock.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = b''
                while len(result_data) < result_len:
                    chunk = master_sock.recv(result_len - len(result_data))
                    if not chunk:
                        break
                    result_data += chunk

                result_text = result_data.decode()
                result.ok(f"'{cmd_text}' -> {result_text}")
            else:
                result.fail(f"Failed to get result for '{cmd_text}'")

        master_sock.close()

    except Exception as e:
        result.fail("Master-Dog communication", str(e))

    # Wait for dog thread
    dog_thread.join(timeout=3)

    # Cleanup
    dog.stop()
    for f in ['test_full_master.json', 'test_full_dog.json']:
        if os.path.exists(f):
            os.remove(f)

    assert result.failed == 0


def test_command_levels(result):
    """Test all command levels"""
    print("\n[TEST] Command Levels")

    dog = DogAgentDog('test_levels_dog.json')
    core = DogCore(dog)

    # Level 1
    level1 = ['坐下', '叫一声', '趴下', '握手', '转圈', '站起']
    for cmd_text in level1:
        cmd = Command(cmd_text, 1)
        resp = core.execute(cmd)
        if resp:
            result.ok(f"L1 '{cmd_text}' -> {resp[:30]}...")
        else:
            result.fail(f"L1 '{cmd_text}' returned empty")

    # Level 2
    level2 = [
        ('运行 echo test', 'test'),
        ('运行 dir', None),  # Just check it doesn't crash
    ]
    for cmd_text, expected in level2:
        cmd = Command(cmd_text, 2)
        resp = core.execute(cmd)
        if resp:
            result.ok(f"L2 '{cmd_text}' -> {resp[:30]}...")
        else:
            result.fail(f"L2 '{cmd_text}' returned empty")

    # Level 3
    level3 = ['整理', '分析', '创建', '搜索']
    for cmd_text in level3:
        cmd = Command(cmd_text, 3)
        resp = core.execute(cmd)
        if resp:
            result.ok(f"L3 '{cmd_text}' -> {resp[:30]}...")
        else:
            result.fail(f"L3 '{cmd_text}' returned empty")

    # Level 4
    level4 = ['巡逻', '监控', '守护']
    for cmd_text in level4:
        cmd = Command(cmd_text, 4)
        resp = core.execute(cmd)
        if resp:
            result.ok(f"L4 '{cmd_text}' -> {resp[:30]}...")
        else:
            result.fail(f"L4 '{cmd_text}' returned empty")

    dog.stop()
    if os.path.exists('test_levels_dog.json'):
        os.remove('test_levels_dog.json')

    assert result.failed == 0


def test_serialization_roundtrip(result):
    """Test data serialization roundtrip"""
    print("\n[TEST] Serialization Roundtrip")

    # Command roundtrip
    cmd1 = Command('测试命令', level=2)
    serialized = cmd1.serialize()
    cmd2 = Command.deserialize(serialized)

    if cmd1.text == cmd2.text and cmd1.level == cmd2.level and cmd1.id == cmd2.id:
        result.ok("Command serialization roundtrip")
    else:
        result.fail("Command serialization roundtrip")

    # Protocol header roundtrip (using struct directly)
    magic = 0x574F4F46
    msg_id = 0xABCDEF01
    payload_len = 512
    msg_type = 0x20

    header = struct.pack('!IIIBBH', magic, msg_id, payload_len, msg_type, 0, 0)
    parsed = struct.unpack('!IIIBBH', header)

    if (parsed[0] == magic and parsed[1] == msg_id and
        parsed[2] == payload_len and parsed[3] == msg_type):
        result.ok("Protocol header roundtrip")
    else:
        result.fail("Protocol header roundtrip")

    assert result.failed == 0


def test_concurrent_commands(result):
    """Test concurrent command execution"""
    print("\n[TEST] Concurrent Commands")

    dog = DogAgentDog('test_concurrent_dog.json')
    core = DogCore(dog)

    results = []
    errors = []

    def execute_command(cmd_text, cmd_level):
        try:
            cmd = Command(cmd_text, cmd_level)
            resp = core.execute(cmd)
            results.append((cmd_text, resp))
        except Exception as e:
            errors.append((cmd_text, str(e)))

    # Run 5 commands concurrently
    threads = []
    for i in range(5):
        t = threading.Thread(target=execute_command, args=(f'运行 echo thread{i}', 2))
        threads.append(t)
        t.start()

    # Wait for all
    for t in threads:
        t.join(timeout=5)

    if errors:
        result.fail(f"Concurrent execution: {len(errors)} errors")
    else:
        result.ok(f"Concurrent execution: {len(results)} commands completed")

    dog.stop()
    if os.path.exists('test_concurrent_dog.json'):
        os.remove('test_concurrent_dog.json')

    assert result.failed == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
