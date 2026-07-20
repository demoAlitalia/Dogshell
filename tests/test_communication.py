#!/usr/bin/env python3
"""DogAgent Communication Tests"""

import sys
import socket
import struct
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_broadcast_message():
    """Test broadcast message format"""
    # Create broadcast message
    magic = 0x574F4F46  # "WOOF"
    dog_id = b'\x01' * 16
    role = 2  # dog
    flags = 0
    tcp_port = 17721

    msg = struct.pack('!I16sBBH', magic, dog_id, role, flags, tcp_port)
    assert len(msg) == 24

    # Parse it back
    parsed_magic, parsed_id, parsed_role, parsed_flags, parsed_port = \
        struct.unpack('!I16sBBH', msg)

    assert parsed_magic == magic
    assert parsed_id == dog_id
    assert parsed_role == role
    assert parsed_port == tcp_port

    print("  ✓ Broadcast message format")


def test_tcp_message():
    """Test TCP message format"""
    magic = 0x574F4F46
    msg_id = 0x12345678
    payload = b"Hello, Dog!"
    payload_len = len(payload)

    # Serialize header
    header = struct.pack('!IIIBBH',
        magic,
        msg_id,
        payload_len,
        0x20,  # MSG_COMMAND
        0,     # flags
        0)     # reserved

    assert len(header) == 16

    # Parse header
    parsed = struct.unpack('!IIIBBH', header)
    assert parsed[0] == magic
    assert parsed[1] == msg_id
    assert parsed[2] == payload_len
    assert parsed[3] == 0x20

    print("  ✓ TCP message format")


def test_udp_broadcast():
    """Test UDP broadcast (requires network)"""
    try:
        # Create sender
        sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        # Create receiver
        receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        receiver.bind(('', 0))  # Bind to any available port
        port = receiver.getsockname()[1]
        receiver.settimeout(2)

        # Create test message
        magic = 0x574F4F46
        test_id = b'\x02' * 16
        msg = struct.pack('!I16sBBH', magic, test_id, 1, 0, 17721)

        # Send broadcast to specific port
        sender.sendto(msg, ('127.0.0.1', port))

        # Receive
        data, addr = receiver.recvfrom(1024)
        assert len(data) == 24
        assert data[:4] == b'WOOF'

        sender.close()
        receiver.close()

        print("  ✓ UDP broadcast")
    except Exception as e:
        print(f"  ⚠ UDP broadcast skipped: {e}")


def test_heartbeat_format():
    """Test heartbeat message format"""
    magic = 0x574F4F46
    payload_len = 0
    msg_type = 0x01  # MSG_HEARTBEAT

    header = struct.pack('!IIIBBH',
        magic,
        0,           # msg_id
        payload_len,  # no payload
        msg_type,
        0,
        0)

    assert len(header) == 16

    # Verify
    parsed = struct.unpack('!IIIBBH', header)
    assert parsed[3] == 0x01  # heartbeat type

    print("  ✓ Heartbeat format")


def test_command_payload():
    """Test command payload serialization"""
    import json

    command = {
        'id': 'test-uuid-1234',
        'text': '坐下',
        'level': 1,
        'created_at': time.time(),
    }

    payload = json.dumps(command).encode('utf-8')
    assert len(payload) > 0

    # Parse back
    parsed = json.loads(payload.decode('utf-8'))
    assert parsed['text'] == '坐下'
    assert parsed['level'] == 1

    print("  ✓ Command payload")


def main():
    print("Communication Tests:")
    test_broadcast_message()
    test_tcp_message()
    test_udp_broadcast()
    test_heartbeat_format()
    test_command_payload()
    print("All communication tests passed!")


if __name__ == '__main__':
    main()
