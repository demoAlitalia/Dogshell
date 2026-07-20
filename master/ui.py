#!/usr/bin/env python3

import sys
import time
import threading
from datetime import datetime

class MasterUI:
    def __init__(self, master):
        self.master = master
        self.running = False

    def run(self):
        
        self.running = True
        self._print_welcome()

        while self.running:
            try:

                cmd = input("\033[92mdog master>\033[0m ").strip()
                if not cmd:
                    continue

                if cmd in ('exit', 'quit', 'q'):
                    self.running = False
                elif cmd == 'status':
                    self._show_status()
                elif cmd == 'find':
                    self._find_dog()
                elif cmd.startswith('send '):
                    self.master.send_command(cmd[5:])
                elif cmd == 'help':
                    self._show_help()
                else:

                    self.master.send_command(cmd)

            except EOFError:
                self.running = False
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")

    def cleanup(self):
        
        self.running = False

    def _print_welcome(self):
        
        print()

    def show_binding_required(self):
        
        print("\n\033[91m⚠ 首次运行，需要进行认主仪式！\033[0m")

    def show_pairing_code(self, code):
        
        print(f)

    def show_waiting(self):
        
        print(".", end="", flush=True)

    def show_binding_success(self):
        
        print(f)

    def show_welcome(self):
        
        print("\n\033[92m🐕 狗狗已连接，等待指令...\033[0m")

    def show_command_sent(self, cmd):
        
        print(f"\033[94m📤 指令已发送: {cmd}\033[0m")

    def show_result(self, result):
        
        print(f"\033[92m📥 执行结果: {result}\033[0m")

    def show_error(self, msg):
        
        print(f"\033[91m❌ 错误: {msg}\033[0m")

    def _show_status(self):
        
        status = self.master.get_status()
        if status:
            print(f"\033[96m📊 狗狗状态: {status}\033[0m")
        else:
            print("\033[91m无法获取状态\033[0m")

    def _find_dog(self):
        
        print("\033[94m🔍 正在寻找狗狗...\033[0m")
        result = self.master.find_dog()
        if result:
            print(f"\033[92m🐕 找到狗狗了！{result}\033[0m")
        else:
            print("\033[91m未找到狗狗\033[0m")

    def _show_help(self):
        
        print()
