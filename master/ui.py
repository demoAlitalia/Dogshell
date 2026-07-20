#!/usr/bin/env python3
"""DogAgent Master - TUI Interface"""

import sys
import time
import threading
from datetime import datetime


class MasterUI:
    def __init__(self, master):
        self.master = master
        self.running = False

    def run(self):
        """Main UI loop"""
        self.running = True
        self._print_welcome()

        while self.running:
            try:
                # Show prompt
                cmd = input("\033[92mdog master>\033[0m ").strip()
                if not cmd:
                    continue

                # Parse command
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
                    # Try as direct command
                    self.master.send_command(cmd)

            except EOFError:
                self.running = False
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit")

    def cleanup(self):
        """Cleanup UI resources"""
        self.running = False

    def _print_welcome(self):
        """Print welcome banner"""
        print("""
\033[93m╔═══════════════════════════════════════════════╗
║         🐕 DogAgent Master v1.0              ║
║         忠诚伙伴 - 主人端                      ║
╚═══════════════════════════════════════════════╝\033[0m
""")

    def show_binding_required(self):
        """Show binding required message"""
        print("\n\033[91m⚠ 首次运行，需要进行认主仪式！\033[0m")

    def show_pairing_code(self, code):
        """Show pairing code for binding"""
        print(f"""
\033[93m┌─────────────────────────────────────────────┐
│  认主仪式进行中...                            │
│                                              │
│  请在狗狗端输入以下配对码:                     │
│                                              │
│         \033[1;96m{code}\033[0m                         │
│                                              │
│  等待狗狗连接...                              │
└─────────────────────────────────────────────┘\033[0m
""")

    def show_waiting(self):
        """Show waiting message"""
        print(".", end="", flush=True)

    def show_binding_success(self):
        """Show binding success"""
        print(f"""

\033[92m╔═══════════════════════════════════════════════╗
║  🎉 认主成功！                                ║
║                                              ║
║  狗狗已经成为你忠诚的伙伴！                     ║
║  你可以开始给它下达指令了。                      ║
╚═══════════════════════════════════════════════╝\033[0m
""")

    def show_welcome(self):
        """Show welcome message"""
        print("\n\033[92m🐕 狗狗已连接，等待指令...\033[0m")

    def show_command_sent(self, cmd):
        """Show command sent message"""
        print(f"\033[94m📤 指令已发送: {cmd}\033[0m")

    def show_result(self, result):
        """Show command result"""
        print(f"\033[92m📥 执行结果: {result}\033[0m")

    def show_error(self, msg):
        """Show error message"""
        print(f"\033[91m❌ 错误: {msg}\033[0m")

    def _show_status(self):
        """Show dog status"""
        status = self.master.get_status()
        if status:
            print(f"\033[96m📊 狗狗状态: {status}\033[0m")
        else:
            print("\033[91m无法获取状态\033[0m")

    def _find_dog(self):
        """Find the dog"""
        print("\033[94m🔍 正在寻找狗狗...\033[0m")
        result = self.master.find_dog()
        if result:
            print(f"\033[92m🐕 找到狗狗了！{result}\033[0m")
        else:
            print("\033[91m未找到狗狗\033[0m")

    def _show_help(self):
        """Show help message"""
        print("""
\033[93m可用命令:
  status          - 查看狗狗状态
  find            - 寻找狗狗
  send <command>  - 发送指令
  <command>       - 直接发送指令
  help            - 显示帮助
  exit            - 退出\033[0m
""")
