#!/usr/bin/env python3

import struct
import json
from enum import IntEnum

DOGAGENT_MAGIC = 0x574F4F46
DOGAGENT_VERSION = 1
DOGAGENT_MAX_MSG = 65536
DOGAGENT_PORT_DISCOVER = 17720
DOGAGENT_PORT_TCP = 17721
MSG_HEADER_SIZE = 16

class MessageType(IntEnum):
    
    HEARTBEAT = 0x01
    BIND_REQUEST = 0x10
    BIND_ACCEPT = 0x11
    BIND_REJECT = 0x12
    COMMAND = 0x20
    COMMAND_RESULT = 0x21
    STATUS_REQUEST = 0x30
    STATUS_RESPONSE = 0x31
    WOOF_BROADCAST = 0x40
    WOOF_REPLY = 0x41
    KEY_EXCHANGE = 0x50

class MsgHeader:
    

    def __init__(self, msg_type=0, msg_id=0, payload_len=0, flags=0, reserved=0):
        self.magic = DOGAGENT_MAGIC
        self.msg_id = msg_id
        self.payload_len = payload_len
        self.msg_type = msg_type
        self.flags = flags
        self.reserved = reserved

    def serialize(self) -> bytes:
        
        return struct.pack('!IIIBBH',
            self.magic,
            self.msg_id,
            self.payload_len,
            self.msg_type,
            self.flags,
            self.reserved
        )

    @classmethod
    def deserialize(cls, data: bytes) -> 'MsgHeader':
        
        if len(data) < MSG_HEADER_SIZE:
            raise ValueError(f"头部数据不足: {len(data)} < {MSG_HEADER_SIZE}")

        magic, msg_id, payload_len, msg_type, flags, reserved = struct.unpack('!IIIBBH', data[:MSG_HEADER_SIZE])

        if magic != DOGAGENT_MAGIC:
            raise ValueError(f"无效的magic: 0x{magic:08X} != 0x{DOGAGENT_MAGIC:08X}")

        if payload_len > DOGAGENT_MAX_MSG:
            raise ValueError(f"负载长度超限: {payload_len} > {DOGAGENT_MAX_MSG}")

        return cls(msg_type=msg_type, msg_id=msg_id, payload_len=payload_len, flags=flags, reserved=reserved)

def pack_message(msg_type: int, payload: bytes, msg_id: int = 0) -> bytes:
    
    header = MsgHeader(msg_type=msg_type, msg_id=msg_id, payload_len=len(payload))
    return header.serialize() + payload

def unpack_message(data: bytes) -> tuple:
    
    header = MsgHeader.deserialize(data)
    payload = data[MSG_HEADER_SIZE:MSG_HEADER_SIZE + header.payload_len]
    return header, payload

def pack_json_message(msg_type: int, message: dict, msg_id: int = 0) -> bytes:
    
    payload = json.dumps(message, ensure_ascii=False).encode('utf-8')
    return pack_message(msg_type, payload, msg_id)

def unpack_json_message(data: bytes) -> tuple:
    
    header, payload = unpack_message(data)
    return header, json.loads(payload.decode('utf-8'))

def pack_bind_request(master_id: str, master_pubkey: bytes, pairing_code: str) -> bytes:
    
    message = {
        'master_id': master_id,
        'master_pubkey': master_pubkey.hex(),
        'pairing_code': pairing_code
    }
    return pack_json_message(MessageType.BIND_REQUEST, message)

def pack_bind_response(accepted: bool, dog_id: str, dog_pubkey: bytes) -> bytes:
    
    message = {
        'accepted': accepted,
        'dog_id': dog_id,
        'dog_pubkey': dog_pubkey.hex()
    }
    return pack_json_message(MessageType.BIND_ACCEPT if accepted else MessageType.BIND_REJECT, message)

def pack_command(command_id: str, text: str, level: int = 1) -> bytes:
    
    message = {
        'id': command_id,
        'text': text,
        'level': level
    }
    return pack_json_message(MessageType.COMMAND, message)

def pack_command_result(command_id: str, success: bool, result: str, error: str = '') -> bytes:
    
    message = {
        'command_id': command_id,
        'success': success,
        'result': result,
        'error': error
    }
    return pack_json_message(MessageType.COMMAND_RESULT, message)

def pack_heartbeat(status: int = 0) -> bytes:
    
    import time
    message = {
        'timestamp': int(time.time()),
        'status': status
    }
    return pack_json_message(MessageType.HEARTBEAT, message)

def pack_key_exchange(public_key: bytes) -> bytes:
    
    return pack_message(MessageType.KEY_EXCHANGE, public_key)

def unpack_key_exchange(data: bytes) -> bytes:
    
    header, payload = unpack_message(data)
    if header.msg_type != MessageType.KEY_EXCHANGE:
        raise ValueError(f"非密钥交换消息: 0x{header.msg_type:02X}")
    return payload

def pack_status_request() -> bytes:
    
    message = {}
    return pack_json_message(MessageType.STATUS_REQUEST, message)

def pack_status_response(dog_id: str, status: int, hostname: str, platform: str, uptime: int) -> bytes:
    
    message = {
        'dog_id': dog_id,
        'status': status,
        'hostname': hostname,
        'platform': platform,
        'uptime': uptime
    }
    return pack_json_message(MessageType.STATUS_RESPONSE, message)
