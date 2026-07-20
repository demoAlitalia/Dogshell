#!/usr/bin/env python3
"""
Live Test: Run Master and Dog programs together
Tests actual program execution and communication
"""

import sys
import os
import time
import socket
import struct
import json
import threading
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def find_free_port():
    """Find a free port for testing"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]


def test_dog_server():
    """Test dog as a TCP server"""
    print("[TEST 1] Dog as TCP Server")
    
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import Command
    
    dog = DogAgentDog('test_live_dog.json')
    core = DogCore(dog)
    
    port = find_free_port()
    print(f"  Dog listening on port {port}")
    
    results = []
    
    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', port))
            server.listen(1)
            server.settimeout(10)
            
            conn, addr = server.accept()
            print(f"  Master connected from {addr[0]}")
            
            while True:
                # Read header
                header = conn.recv(8)
                if not header or len(header) < 8:
                    break
                
                magic, length = struct.unpack('!II', header)
                if magic != 0x574F4F46:
                    break
                
                # Read payload
                data = b''
                while len(data) < length:
                    chunk = conn.recv(length - len(data))
                    if not chunk:
                        break
                    data += chunk
                
                if not data:
                    break
                
                # Parse and execute command
                cmd_data = json.loads(data.decode())
                cmd = Command(cmd_data['text'], cmd_data.get('level'))
                result = core.execute(cmd)
                results.append((cmd_data['text'], result))
                
                # Send result back
                result_bytes = result.encode()
                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                conn.sendall(result_header + result_bytes)
            
            conn.close()
            server.close()
        except Exception as e:
            print(f"  Server error: {e}")
    
    # Start dog server
    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)
    
    # Master connects and sends commands
    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  Master connected")
        
        # Test commands
        test_cmds = [
            ('坐下', 1),
            ('叫一声', 1),
            ('运行 echo hello', 2),
            ('status', 1),
        ]
        
        for cmd_text, cmd_level in test_cmds:
            # Build and send command
            cmd = {
                'id': f'test-{cmd_text}',
                'text': cmd_text,
                'level': cmd_level,
                'created_at': time.time()
            }
            cmd_json = json.dumps(cmd)
            cmd_bytes = cmd_json.encode()
            
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            master.sendall(header + cmd_bytes)
            
            # Receive result
            result_header = master.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = b''
                while len(result_data) < result_len:
                    chunk = master.recv(result_len - len(result_data))
                    if not chunk:
                        break
                    result_data += chunk
                
                result_text = result_data.decode()
                print(f"  OK: '{cmd_text}' -> {result_text[:50]}")
            else:
                print(f"  FAIL: No result for '{cmd_text}'")
        
        master.close()
        
    except Exception as e:
        print(f"  Master error: {e}")
    
    dog_thread.join(timeout=3)
    dog.stop()
    
    if os.path.exists('test_live_dog.json'):
        os.remove('test_live_dog.json')
    
    print(f"  Results: {len(results)} commands executed")
    assert len(results) == len(test_cmds)


def test_binding_ceremony():
    """Test the binding ceremony"""
    print("\n[TEST 2] Binding Ceremony")
    
    from master.master import DogAgentMaster
    from master.config import MasterConfig
    from dog.dog import DogAgentDog
    from dog.config import DogConfig
    
    # Create configs
    master_config = MasterConfig('test_live_master_bind.json')
    dog_config = DogConfig('test_live_dog_bind.json')
    
    # Create instances
    master = DogAgentMaster('test_live_master_bind.json')
    dog = DogAgentDog('test_live_dog_bind.json')
    
    # Test binding code generation
    from master.connector import MasterConnector
    connector = MasterConnector(master_config)
    code = connector.start_binding()
    print(f"  Pairing code generated: {code}")
    assert len(code) == 6, "Code should be 6 characters"
    
    # Test dog broadcasting
    from dog.connector import DogConnector
    dog_connector = DogConnector(dog_config)
    print("  Dog connector created")
    
    # Cleanup
    connector.disconnect()
    dog.stop()
    master.stop()
    
    for f in ['test_live_master_bind.json', 'test_live_dog_bind.json']:
        if os.path.exists(f):
            os.remove(f)
    
    print("  OK: Binding ceremony components work")


def test_command_execution_flow():
    """Test complete command execution flow"""
    print("\n[TEST 3] Command Execution Flow")
    
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import CommandBuilder, Command
    
    dog = DogAgentDog('test_live_flow.json')
    core = DogCore(dog)
    builder = CommandBuilder()
    
    # Test all command types
    commands = [
        # Level 1
        ('坐下', '🐕 坐下了！汪！'),
        ('叫一声', '🐕 汪汪汪！'),
        ('趴下', '🐕 趴下了，等待下一个指令'),
        ('握手', '🐕 伸出爪子，握手！'),
        ('转圈', '🐕 转了一个圈！'),
        ('站起', '🐕 站起来了！'),
        
        # Level 2
        ('运行 echo test123', 'test123'),
        ('运行 echo hello world', 'hello world'),
    ]
    
    passed = 0
    for cmd_text, expected in commands:
        cmd = builder.build(cmd_text)
        result = core.execute(cmd)
        
        if expected in result:
            print(f"  OK: '{cmd_text}' -> {result[:40]}")
            passed += 1
        else:
            print(f"  FAIL: '{cmd_text}' expected '{expected}' got '{result[:40]}'")
    
    dog.stop()
    if os.path.exists('test_live_flow.json'):
        os.remove('test_live_flow.json')
    
    print(f"  Results: {passed}/{len(commands)} commands passed")
    assert passed == len(commands)


def test_concurrent_masters():
    """Test multiple masters connecting (simulated)"""
    print("\n[TEST 4] Concurrent Connections")
    
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import Command
    
    dog = DogAgentDog('test_live_concurrent.json')
    core = DogCore(dog)
    
    port = find_free_port()
    results = []
    errors = []
    
    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', port))
            server.listen(5)
            server.settimeout(15)
            
            for _ in range(3):  # Accept 3 connections
                conn, addr = server.accept()
                
                # Handle each connection in a thread
                def handle_client(c):
                    try:
                        header = c.recv(8)
                        if len(header) >= 8:
                            _, length = struct.unpack('!II', header)
                            data = b''
                            while len(data) < length:
                                chunk = c.recv(length - len(data))
                                if not chunk:
                                    break
                                data += chunk
                            
                            if data:
                                cmd_data = json.loads(data.decode())
                                cmd = Command(cmd_data['text'], cmd_data.get('level'))
                                result = core.execute(cmd)
                                results.append(result)
                                
                                # Send result
                                result_bytes = result.encode()
                                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                                c.sendall(result_header + result_bytes)
                    except Exception as e:
                        errors.append(str(e))
                    finally:
                        c.close()
                
                threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
            
            server.close()
        except Exception as e:
            errors.append(str(e))
    
    # Start server
    server_thread = threading.Thread(target=dog_server, daemon=True)
    server_thread.start()
    time.sleep(0.5)
    
    # Multiple clients connect
    def client_worker(client_id):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(('127.0.0.1', port))
            
            cmd = {
                'id': f'client-{client_id}',
                'text': f'运行 echo client{client_id}',
                'level': 2,
                'created_at': time.time()
            }
            cmd_json = json.dumps(cmd)
            cmd_bytes = cmd_json.encode()
            
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            sock.sendall(header + cmd_bytes)
            
            result_header = sock.recv(8)
            if len(result_header) >= 8:
                _, result_len = struct.unpack('!II', result_header)
                result_data = sock.recv(result_len)
                return result_data.decode()
        except Exception as e:
            errors.append(f"Client {client_id}: {e}")
        return None
    
    # Start 3 clients
    threads = []
    for i in range(3):
        t = threading.Thread(target=lambda i=i: client_worker(i))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join(timeout=5)
    
    server_thread.join(timeout=5)
    dog.stop()
    
    if os.path.exists('test_live_concurrent.json'):
        os.remove('test_live_concurrent.json')
    
    if errors:
        print(f"  Errors: {errors}")
    
    print(f"  Results: {len(results)} clients served")
    assert len(results) == 3


def main():
    print("=" * 60)
    print("DogAgent Live Test - Running Actual Programs")
    print("=" * 60)
    print()
    
    tests = [
        ("Dog TCP Server", test_dog_server),
        ("Binding Ceremony", test_binding_ceremony),
        ("Command Execution Flow", test_command_execution_flow),
        ("Concurrent Connections", test_concurrent_masters),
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
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
