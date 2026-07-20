#!/usr/bin/env python3
"""DogAgent Dog - Find Master module"""

import time
import socket
import struct
import threading


class FindMaster:
    """Find master module - helps dog locate master when disconnected"""

    def __init__(self, dog):
        self.dog = dog
        self.finding = False
        self.thread = None
        self.attempt_count = 0
        self.max_attempts = 60  # Try for 5 minutes

    def start_finding(self):
        """Start finding master"""
        if self.finding:
            return

        self.finding = True
        self.attempt_count = 0
        self.thread = threading.Thread(target=self._find_loop, daemon=True)
        self.thread.start()
        print("\033[93m🐕 进入寻主模式...\033[0m")

    def stop(self):
        """Stop finding"""
        self.finding = False
        if self.thread:
            self.thread.join(timeout=5)

    def _find_loop(self):
        """Main finding loop"""
        while self.finding and self.attempt_count < self.max_attempts:
            self.attempt_count += 1

            # Try LAN discovery
            if self._try_lan():
                print(f"\n\033[92m🐕 找到主人了！第 {self.attempt_count} 次尝试\033[0m")
                self._reconnect()
                return

            # Try cloud relay
            if self._try_cloud():
                print(f"\n\033[92m🐕 通过云端找到主人！\033[0m")
                self._reconnect()
                return

            # Show progress
            progress = "🐕" + "." * (self.attempt_count % 5)
            print(f"\r{progress} 寻主中... ({self.attempt_count}/{self.max_attempts})", end="", flush=True)

            time.sleep(5)  # Wait 5 seconds between attempts

        print(f"\n\033[91m🐕 寻主超时，已尝试 {self.max_attempts} 次\033[0m")

    def _try_lan(self):
        """Try to find master via LAN"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.settimeout(3)

            # Send discovery broadcast
            dog_id = self.dog.config.dog_id.encode()[:16].ljust(16, b'\0')
            broadcast = struct.pack('!I16sBBH',
                0x574F4F46,
                dog_id,
                2,  # role = dog
                0,
                self.dog.config.get('tcp_port', 17721))

            sock.sendto(broadcast, ('<broadcast>', self.dog.config.get('lan_port', 17720)))

            # Wait for reply
            try:
                data, addr = sock.recvfrom(1024)
                if len(data) >= 24:
                    magic = struct.unpack('!I', data[0:4])[0]
                    if magic == 0x574F4F46:
                        return addr
            except socket.timeout:
                pass

            sock.close()
            return None

        except Exception:
            return None

    def _try_cloud(self):
        """Try to find master via cloud relay"""
        # Placeholder for cloud relay implementation
        return None

    def _reconnect(self):
        """Reconnect to master"""
        try:
            # Try to reconnect via TCP
            master_addr = self.dog.config.get('master_addr')
            if master_addr:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.connect((master_addr, self.dog.config.get('tcp_port', 17721)))
                self.dog.connector._sock = sock
                self.dog.connector.connected = True
                print("\033[92m🐕 已重新连接到主人！\033[0m")
        except Exception as e:
            print(f"\033[91m重连失败: {e}\033[0m")
