#!/usr/bin/env python3

import os
import hashlib
import hmac
import struct
import json
import time
import secrets
from typing import Tuple, Optional

class DogAgentCrypto:
    

    KEY_SIZE = 32
    NONCE_SIZE = 12
    TAG_SIZE = 16

    def __init__(self):
        self.shared_key = None
        self.my_secret = None
        self.my_public = None
        self.peer_public = None

    def generate_keypair(self) -> Tuple[bytes, bytes]:
        

        self.my_secret = secrets.token_bytes(self.KEY_SIZE)

        self.my_public = hashlib.sha256(self.my_secret).digest()
        return self.my_public, self.my_secret

    def derive_shared_key(self, peer_public: bytes) -> bytes:
        
        if not self.my_secret:
            raise ValueError("密钥对未派生")

        combined = bytes(a ^ b for a, b in zip(self.my_public, peer_public))
        self.shared_key = hashlib.sha256(combined).digest()

        self.peer_public = peer_public
        return self.shared_key

    def encrypt(self, plaintext: bytes) -> Tuple[bytes, bytes, bytes]:
        
        if not self.shared_key:
            raise ValueError("共享密钥未派生")

        nonce = secrets.token_bytes(self.NONCE_SIZE)

        key_stream = self._generate_key_stream(nonce, len(plaintext))
        ciphertext = bytes(a ^ b for a, b in zip(plaintext, key_stream))

        tag = hmac.new(
            self.shared_key,
            nonce + ciphertext,
            hashlib.sha256
        ).digest()[:self.TAG_SIZE]

        return nonce, ciphertext, tag

    def decrypt(self, nonce: bytes, ciphertext: bytes, tag: bytes) -> bytes:
        
        if not self.shared_key:
            raise ValueError("共享密钥未派生")

        expected_tag = hmac.new(
            self.shared_key,
            nonce + ciphertext,
            hashlib.sha256
        ).digest()[:self.TAG_SIZE]

        if not hmac.compare_digest(tag, expected_tag):
            raise ValueError("认证失败：数据可能被篡改")

        key_stream = self._generate_key_stream(nonce, len(ciphertext))
        plaintext = bytes(a ^ b for a, b in zip(ciphertext, key_stream))

        return plaintext

    def _generate_key_stream(self, nonce: bytes, length: int) -> bytes:
        
        key_stream = b''
        counter = 0
        while len(key_stream) < length:

            block = hmac.new(
                self.shared_key,
                nonce + struct.pack('>I', counter),
                hashlib.sha256
            ).digest()
            key_stream += block
            counter += 1
        return key_stream[:length]

    def encrypt_message(self, message: dict) -> bytes:
        

        plaintext = json.dumps(message, ensure_ascii=False).encode('utf-8')

        nonce, ciphertext, tag = self.encrypt(plaintext)

        encrypted = nonce + tag + ciphertext
        return encrypted

    def decrypt_message(self, encrypted: bytes) -> dict:
        

        if len(encrypted) < self.NONCE_SIZE + self.TAG_SIZE:
            raise ValueError("加密数据太短")

        nonce = encrypted[:self.NONCE_SIZE]
        tag = encrypted[self.NONCE_SIZE:self.NONCE_SIZE + self.TAG_SIZE]
        ciphertext = encrypted[self.NONCE_SIZE + self.TAG_SIZE:]

        plaintext = self.decrypt(nonce, ciphertext, tag)

        return json.loads(plaintext.decode('utf-8'))

class KeyExchange:
    

    def __init__(self):
        self.crypto = DogAgentCrypto()
        self.my_public, self.my_secret = self.crypto.generate_keypair()

    def get_public_key(self) -> bytes:
        
        return self.my_public

    def process_peer_key(self, peer_public: bytes) -> bytes:
        
        return self.crypto.derive_shared_key(peer_public)

    def get_crypto(self) -> DogAgentCrypto:
        
        return self.crypto

def test_crypto():
    
    print("测试加密模块...")

    alice = KeyExchange()
    bob = KeyExchange()

    alice.process_peer_key(bob.get_public_key())
    bob.process_peer_key(alice.get_public_key())

    assert alice.get_crypto().shared_key == bob.get_crypto().shared_key
    print("  共享密钥派生正确")

    test_message = {
        'id': 'test-123',
        'text': '坐下',
        'level': 1,
        'created_at': time.time()
    }

    encrypted = alice.get_crypto().encrypt_message(test_message)
    print(f"  原始消息: {test_message}")
    print(f"  加密后长度: {len(encrypted)} 字节")

    decrypted = bob.get_crypto().decrypt_message(encrypted)
    print(f"  解密后: {decrypted}")

    assert decrypted['text'] == test_message['text']
    assert decrypted['level'] == test_message['level']
    print("  加密解密测试通过")

    try:
        tampered = bytearray(encrypted)
        tampered[20] ^= 0xFF
        bob.get_crypto().decrypt_message(bytes(tampered))
        print("  篡改检测失败")
    except ValueError as e:
        print(f"  篡改检测成功: {e}")

    print("加密模块测试完成")

if __name__ == '__main__':
    test_crypto()
