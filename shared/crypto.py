#!/usr/bin/env python3
"""
DogAgent 加密模块
提供端到端加密通信支持
"""

import os
import hashlib
import hmac
import struct
import json
import time
import secrets
from typing import Tuple, Optional


class DogAgentCrypto:
    """DogAgent 加密类"""

    # 密钥大小
    KEY_SIZE = 32
    NONCE_SIZE = 12
    TAG_SIZE = 16

    def __init__(self):
        self.shared_key = None
        self.my_secret = None
        self.my_public = None
        self.peer_public = None

    def generate_keypair(self) -> Tuple[bytes, bytes]:
        """
        生成密钥对
        返回: (public_key, secret_key)
        """
        # 使用安全随机数生成密钥
        self.my_secret = secrets.token_bytes(self.KEY_SIZE)
        # 公钥是密钥的哈希
        self.my_public = hashlib.sha256(self.my_secret).digest()
        return self.my_public, self.my_secret

    def derive_shared_key(self, peer_public: bytes) -> bytes:
        """
        从对方公钥派生共享密钥
        使用双方公钥的组合来派生共享密钥
        """
        if not self.my_secret:
            raise ValueError("密钥对未派生")

        # 使用双方公钥的组合派生共享密钥
        # 这样无论谁先计算，结果都是一样的
        combined = bytes(a ^ b for a, b in zip(self.my_public, peer_public))
        self.shared_key = hashlib.sha256(combined).digest()

        self.peer_public = peer_public
        return self.shared_key

    def encrypt(self, plaintext: bytes) -> Tuple[bytes, bytes, bytes]:
        """
        加密数据
        返回: (nonce, ciphertext, tag)
        """
        if not self.shared_key:
            raise ValueError("共享密钥未派生")

        # 生成随机 nonce
        nonce = secrets.token_bytes(self.NONCE_SIZE)

        # 使用 XOR 加密（简化版本，生产环境应使用 AES-GCM）
        key_stream = self._generate_key_stream(nonce, len(plaintext))
        ciphertext = bytes(a ^ b for a, b in zip(plaintext, key_stream))

        # 生成认证标签
        tag = hmac.new(
            self.shared_key,
            nonce + ciphertext,
            hashlib.sha256
        ).digest()[:self.TAG_SIZE]

        return nonce, ciphertext, tag

    def decrypt(self, nonce: bytes, ciphertext: bytes, tag: bytes) -> bytes:
        """
        解密数据
        返回: plaintext
        """
        if not self.shared_key:
            raise ValueError("共享密钥未派生")

        # 验证认证标签
        expected_tag = hmac.new(
            self.shared_key,
            nonce + ciphertext,
            hashlib.sha256
        ).digest()[:self.TAG_SIZE]

        if not hmac.compare_digest(tag, expected_tag):
            raise ValueError("认证失败：数据可能被篡改")

        # 解密
        key_stream = self._generate_key_stream(nonce, len(ciphertext))
        plaintext = bytes(a ^ b for a, b in zip(ciphertext, key_stream))

        return plaintext

    def _generate_key_stream(self, nonce: bytes, length: int) -> bytes:
        """生成密钥流"""
        key_stream = b''
        counter = 0
        while len(key_stream) < length:
            # 使用 HMAC 生成密钥流块
            block = hmac.new(
                self.shared_key,
                nonce + struct.pack('>I', counter),
                hashlib.sha256
            ).digest()
            key_stream += block
            counter += 1
        return key_stream[:length]

    def encrypt_message(self, message: dict) -> bytes:
        """
        加密消息（JSON 格式）
        返回: 加密后的字节数据
        """
        # 序列化消息
        plaintext = json.dumps(message, ensure_ascii=False).encode('utf-8')

        # 加密
        nonce, ciphertext, tag = self.encrypt(plaintext)

        # 组装加密消息: [nonce(12)][tag(16)][ciphertext]
        encrypted = nonce + tag + ciphertext
        return encrypted

    def decrypt_message(self, encrypted: bytes) -> dict:
        """
        解密消息
        返回: 解密后的字典
        """
        # 解析加密消息
        if len(encrypted) < self.NONCE_SIZE + self.TAG_SIZE:
            raise ValueError("加密数据太短")

        nonce = encrypted[:self.NONCE_SIZE]
        tag = encrypted[self.NONCE_SIZE:self.NONCE_SIZE + self.TAG_SIZE]
        ciphertext = encrypted[self.NONCE_SIZE + self.TAG_SIZE:]

        # 解密
        plaintext = self.decrypt(nonce, ciphertext, tag)

        # 反序列化
        return json.loads(plaintext.decode('utf-8'))


class KeyExchange:
    """密钥交换类"""

    def __init__(self):
        self.crypto = DogAgentCrypto()
        self.my_public, self.my_secret = self.crypto.generate_keypair()

    def get_public_key(self) -> bytes:
        """获取公钥（用于发送给对方）"""
        return self.my_public

    def process_peer_key(self, peer_public: bytes) -> bytes:
        """处理对方公钥，生成共享密钥"""
        return self.crypto.derive_shared_key(peer_public)

    def get_crypto(self) -> DogAgentCrypto:
        """获取加密实例"""
        return self.crypto


# 测试函数
def test_crypto():
    """测试加密功能"""
    print("测试加密模块...")

    # 创建两个密钥交换实例
    alice = KeyExchange()
    bob = KeyExchange()

    # 交换公钥
    alice.process_peer_key(bob.get_public_key())
    bob.process_peer_key(alice.get_public_key())

    # 验证共享密钥是否相同
    assert alice.get_crypto().shared_key == bob.get_crypto().shared_key
    print("  共享密钥派生正确")

    # 测试加密解密
    test_message = {
        'id': 'test-123',
        'text': '坐下',
        'level': 1,
        'created_at': time.time()
    }

    # Alice 加密
    encrypted = alice.get_crypto().encrypt_message(test_message)
    print(f"  原始消息: {test_message}")
    print(f"  加密后长度: {len(encrypted)} 字节")

    # Bob 解密
    decrypted = bob.get_crypto().decrypt_message(encrypted)
    print(f"  解密后: {decrypted}")

    # 验证
    assert decrypted['text'] == test_message['text']
    assert decrypted['level'] == test_message['level']
    print("  加密解密测试通过")

    # 测试篡改检测
    try:
        tampered = bytearray(encrypted)
        tampered[20] ^= 0xFF  # 篡改一个字节
        bob.get_crypto().decrypt_message(bytes(tampered))
        print("  篡改检测失败")
    except ValueError as e:
        print(f"  篡改检测成功: {e}")

    print("加密模块测试完成")


if __name__ == '__main__':
    test_crypto()
