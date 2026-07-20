#!/usr/bin/env python3
"""DogAgent Dog - 狗狗端入口"""

import os
import sys
import platform
import json
import time
import signal
import asyncio
import argparse
from pathlib import Path

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dog.core import DogCore
from dog.config import DogConfig
from dog.connector import DogConnector
from dog.find_master import FindMaster


class DogAgentDog:
    def __init__(self, config_path=None):
        self.config = DogConfig(config_path)
        self.connector = DogConnector(self.config)
        self.finder = FindMaster(self)
        self.core = DogCore(self)
        self.running = False

    def start(self):
        """Start the dog application"""
        self.running = True
        signal.signal(signal.SIGINT, self._signal_handler)

        # Check if already bound
        if not self.config.has_binding():
            print("\033[93m🐕 等待主人认领...\033[0m")
            self._wait_for_binding()
        else:
            self._load_binding()

        # Start main loop
        print("\033[92m🐕 狗狗启动完成，等待主人指令！\033[0m")
        try:
            self.core.run()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def _wait_for_binding(self):
        """Wait for master to bind"""
        self.connector.start_broadcasting()

        while self.running:
            master = self.connector.wait_for_master(timeout=30)
            if master:
                print(f"\n\033[92m🐕 发现主人！正在建立连接...\033[0m")
                if self.connector.establish_binding(master):
                    self.config.save_binding(self.connector.binding_info)
                    print("\033[92m🐕 认主成功！汪汪！\033[0m")
                    return True

            # Play "searching" animation
            print(".", end="", flush=True)

        return False

    def _load_binding(self):
        """Load existing binding"""
        self.connector.load_binding(self.config.binding_path)
        print("\033[92m🐕 重新连接到主人...\033[0m")

    def execute_command(self, command):
        """Execute a command from master"""
        return self.core.execute(command)

    def enter_find_mode(self):
        """Enter find master mode"""
        self.finder.start_finding()

    def stop(self):
        """Stop the application"""
        self.running = False
        self.connector.disconnect()
        self.finder.stop()

    def _signal_handler(self, signum, frame):
        self.stop()
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description='DogAgent Dog - 忠诚伙伴狗狗端')
    parser.add_argument('-c', '--config', help='Config file path')
    parser.add_argument('-b', '--bind', action='store_true', help='Force re-binding')
    parser.add_argument('-m', '--mode', choices=['lan', 'cloud', 'p2p', 'auto'],
                        default='auto', help='Connection mode')
    parser.add_argument('--relay', help='Cloud relay URL')
    args = parser.parse_args()

    dog = DogAgentDog(args.config)

    if args.bind:
        dog.config.clear_binding()

    if args.mode:
        dog.config.set_mode(args.mode)

    if args.relay:
        dog.config.set_relay_url(args.relay)

    dog.start()


if __name__ == '__main__':
    main()
