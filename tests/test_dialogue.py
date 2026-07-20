#!/usr/bin/env python3
"""
测试主人端和狗狗端的实际对话功能
模拟真实的主人-狗狗交互场景
"""

import sys
import os
import platform
import socket
import struct
import json
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]


class DialogueTester:
    def __init__(self):
        self.port = find_free_port()
        self.dog = None
        self.core = None
        self.results = []

    def setup(self):
        """初始化狗狗端"""
        from dog.dog import DogAgentDog
        from dog.core import DogCore

        self.dog = DogAgentDog('test_dialogue_dog.json')
        self.core = DogCore(self.dog)

    def cleanup(self):
        """清理"""
        if self.dog:
            self.dog.stop()
        if os.path.exists('test_dialogue_dog.json'):
            os.remove('test_dialogue_dog.json')

    def run_dialogue_test(self):
        """运行对话测试"""
        print("=" * 60)
        print("🐕 DogAgent 主人-狗狗对话测试")
        print("=" * 60)
        print()

        # 启动狗狗服务
        def dog_server():
            from master.commands import Command

            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', self.port))
            server.listen(1)
            server.settimeout(30)

            try:
                conn, addr = server.accept()
                print(f"  📡 主人已连接: {addr[0]}")
                print()

                while True:
                    # 读取命令
                    header = conn.recv(8)
                    if not header or len(header) < 8:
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

                    if not data:
                        break

                    # 解析并执行命令
                    cmd_data = json.loads(data.decode('utf-8'))
                    cmd = Command(cmd_data['text'], cmd_data.get('level'))
                    result = self.core.execute(cmd)
                    self.results.append((cmd_data['text'], result))

                    # 发送结果
                    result_bytes = result.encode('utf-8')
                    result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                    conn.sendall(result_header + result_bytes)

                conn.close()
            except Exception as e:
                print(f"  狗狗服务错误: {e}")
            finally:
                server.close()

        # 启动狗狗服务线程
        dog_thread = threading.Thread(target=dog_server, daemon=True)
        dog_thread.start()
        time.sleep(0.5)

        # 主人端连接
        try:
            master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            master.connect(('127.0.0.1', self.port))
            print("  ✅ 主人端已连接到狗狗端")
            print()

            # 对话场景测试
            dialogue_scenarios = [
                # 场景1: 日常问候
                ("【场景1: 日常问候】", [
                    ("坐下", "日常指令"),
                    ("叫一声", "打招呼"),
                    ("握手", "友好互动"),
                ]),

                # 场景2: 文件操作
                ("【场景2: 文件操作】", [
                    ("运行 echo 这是测试文件内容", "创建内容"),
                    ("运行 echo hello world", "英文内容"),
                    ("运行 dir", "查看目录"),
                ]),

                # 场景3: 系统信息
                ("【场景3: 系统信息】", [
                    ("status", "查看状态"),
                ]),

                # 场景4: 复杂指令
                ("【场景4: 复杂指令】", [
                    ("整理", "整理文件"),
                    ("分析", "分析数据"),
                    ("搜索", "搜索内容"),
                ]),

                # 场景5: 巡逻模式
                ("【场景5: 巡逻模式】", [
                    ("巡逻", "进入巡逻"),
                    ("监控", "监控模式"),
                    ("守护", "守护模式"),
                    ("巡逻", "退出巡逻"),
                ]),
            ]

            for scenario_name, commands in dialogue_scenarios:
                print(f"  {scenario_name}")
                print("  " + "-" * 50)

                for cmd_text, description in commands:
                    # 主人发送命令
                    print(f"  👤 主人: {cmd_text} ({description})")

                    cmd = {
                        'id': f'dialogue-{cmd_text}',
                        'text': cmd_text,
                        'level': self._get_cmd_level(cmd_text),
                        'created_at': time.time()
                    }
                    cmd_json = json.dumps(cmd, ensure_ascii=False)
                    cmd_bytes = cmd_json.encode('utf-8')

                    header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
                    master.sendall(header + cmd_bytes)

                    # 接收狗狗回复
                    result_header = master.recv(8)
                    if len(result_header) >= 8:
                        _, result_len = struct.unpack('!II', result_header)
                        result_data = b''
                        while len(result_data) < result_len:
                            chunk = master.recv(result_len - len(result_data))
                            if not chunk:
                                break
                            result_data += chunk

                        result_text = result_data.decode('utf-8')
                        print(f"  🐕 狗狗: {result_text}")
                    else:
                        print(f"  🐕 狗狗: [无回复]")

                    print()
                    time.sleep(0.5)

                print()

            master.close()

        except Exception as e:
            print(f"  连接错误: {e}")
            import traceback
            traceback.print_exc()

        # 等待狗狗线程结束
        dog_thread.join(timeout=3)

    def _get_cmd_level(self, cmd_text):
        """获取命令级别"""
        simple_cmds = ['坐下', '叫一声', '趴下', '握手', '转圈', '站起', 'status']
        if cmd_text in simple_cmds:
            return 1
        elif cmd_text.startswith('运行') or cmd_text.startswith('查看'):
            return 2
        elif cmd_text in ['整理', '分析', '创建', '搜索']:
            return 3
        elif cmd_text in ['巡逻', '监控', '守护']:
            return 4
        return 2

    def run(self):
        """运行测试"""
        try:
            self.setup()
            self.run_dialogue_test()

            print("=" * 60)
            print(f"✅ 对话测试完成，共执行 {len(self.results)} 条指令")
            print("=" * 60)

            # 显示统计
            print()
            print("【执行统计】")
            for i, (cmd, result) in enumerate(self.results, 1):
                print(f"  {i:2d}. {cmd:20s} -> {result[:40]}...")

        except Exception as e:
            print(f"测试错误: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()


def main():
    tester = DialogueTester()
    tester.run()


if __name__ == '__main__':
    main()
