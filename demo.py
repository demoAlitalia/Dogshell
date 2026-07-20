#!/usr/bin/env python3

import sys
import os
import platform
import time
import socket
import struct
import json
import threading
from pathlib import Path

if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

sys.path.insert(0, str(Path(__file__).parent))

from master.commands import CommandBuilder, Command
from master.connector import MasterConnector
from master.config import MasterConfig
from dog.dog import DogAgentDog
from dog.core import DogCore

def print_banner():
    
    print()

def demo_binding():
    
    print("=" * 60)
    print("【认主仪式演示】")
    print("=" * 60)
    

    config = MasterConfig('demo_master.json')
    connector = MasterConnector(config)
    pairing_code = connector.start_binding()
    
    print(f)
    
    time.sleep(2)
    print("🐕 狗狗端发现主人广播，正在连接...")
    time.sleep(1)
    print("🐕 狗狗端已连接，验证配对码...")
    time.sleep(1)
    print("🐕 配对码验证成功！")
    time.sleep(1)
    print()
    
    connector.disconnect()
    if os.path.exists('demo_master.json'):
        os.remove('demo_master.json')
    
    time.sleep(2)

def demo_commands():
    
    print("=" * 60)
    print("【指令交互演示】")
    print("=" * 60)
    
    dog = DogAgentDog('demo_dog.json')
    core = DogCore(dog)
    builder = CommandBuilder()
    

    demo_cmds = [

        ("主人: 坐下", "坐下"),
        ("主人: 叫一声", "叫一声"),
        ("主人: 握手", "握手"),
        ("主人: 转圈", "转圈"),
        

        ("主人: 运行 echo Hello DogAgent", "运行 echo Hello DogAgent"),
        ("主人: 运行 echo 今天天气真好", "运行 echo 今天天气真好"),
        

        ("主人: 整理桌面", "整理桌面"),
        ("主人: 搜索文件", "搜索文件"),
        

        ("主人: 进入巡逻模式", "巡逻"),
        ("主人: 退出巡逻模式", "巡逻"),
    ]
    
    print()
    for desc, cmd_text in demo_cmds:
        print(f"  {desc}")
        time.sleep(0.5)
        
        cmd = builder.build(cmd_text)
        result = core.execute(cmd)
        
        print(f"  🐕 狗狗: {result}")
        print()
        time.sleep(1)
    
    dog.stop()
    if os.path.exists('demo_dog.json'):
        os.remove('demo_dog.json')

def demo_communication():
    
    print("=" * 60)
    print("【网络通信演示】")
    print("=" * 60)
    

    dog = DogAgentDog('demo_comm_dog.json')
    core = DogCore(dog)
    
    port = 17800 + (os.getpid() % 1000)
    
    def dog_server():
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(('127.0.0.1', port))
            server.listen(1)
            server.settimeout(15)
            
            conn, addr = server.accept()
            
            while True:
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
                
                cmd_data = json.loads(data.decode())
                cmd = Command(cmd_data['text'], cmd_data.get('level'))
                result = core.execute(cmd)
                
                result_bytes = result.encode()
                result_header = struct.pack('!II', 0x574F4F46, len(result_bytes))
                conn.sendall(result_header + result_bytes)
            
            conn.close()
            server.close()
        except Exception as e:
            pass
    

    dog_thread = threading.Thread(target=dog_server, daemon=True)
    dog_thread.start()
    time.sleep(0.5)
    
    print(f)
    

    try:
        master = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        master.connect(('127.0.0.1', port))
        print("  ✅ 主人端已连接到狗狗端\n")
        

        commands = [
            ('坐下', 1),
            ('叫一声', 1),
            ('运行 echo 网络通信测试成功', 2),
            ('status', 1),
        ]
        
        for cmd_text, cmd_level in commands:
            print(f"  📤 主人发送: {cmd_text}")
            
            cmd = {
                'id': f'demo-{cmd_text}',
                'text': cmd_text,
                'level': cmd_level,
                'created_at': time.time()
            }
            cmd_json = json.dumps(cmd)
            cmd_bytes = cmd_json.encode()
            
            header = struct.pack('!II', 0x574F4F46, len(cmd_bytes))
            master.sendall(header + cmd_bytes)
            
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
                print(f"  📥 狗狗回复: {result_text[:60]}")
            print()
            time.sleep(1)
        
        master.close()
        
    except Exception as e:
        print(f"  连接错误: {e}")
    
    dog_thread.join(timeout=3)
    dog.stop()
    
    if os.path.exists('demo_comm_dog.json'):
        os.remove('demo_comm_dog.json')

def main():
    print_banner()
    

    demo_binding()
    

    demo_commands()
    

    demo_communication()
    
    print("=" * 60)
    print("演示完成！")
    print("=" * 60)
    print()

if __name__ == '__main__':
    main()
