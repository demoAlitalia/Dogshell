#!/usr/bin/env python3
"""
DogAgent 中继服务器
支持 WebSocket 和 HTTP 长轮询两种连接方式
"""

import sys
import os
import platform
import asyncio
import json
import time
import uuid
import hashlib
import threading
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False
    print("⚠ websockets 未安装，仅支持 HTTP 长轮询模式")


class RelayServer:
    """中继服务器 - 支持 WebSocket 和 HTTP 长轮询"""

    def __init__(self, host='0.0.0.0', port=8765):
        self.host = host
        self.port = port
        self.clients = {}  # {client_id: {'role': ..., 'messages': [], 'websocket': ...}}
        self.auth_tokens = {}  # {token: client_id}

    def handle_http_request(self, handler):
        """处理 HTTP 请求"""
        path = handler.path
        method = handler.command

        if path == '/ping':
            return {'status': 'ok', 'timestamp': time.time()}

        elif path == '/register' and method == 'POST':
            return self._handle_register_http(handler)

        elif path.startswith('/poll/') and method == 'GET':
            client_id = path.split('/')[-1]
            return self._handle_poll(client_id)

        elif path == '/relay' and method == 'POST':
            return self._handle_relay_http(handler)

        elif path.startswith('/disconnect/') and method == 'POST':
            client_id = path.split('/')[-1]
            return self._handle_disconnect(client_id)

        else:
            return {'error': 'Not found'}

    def _handle_register_http(self, handler):
        """处理 HTTP 注册请求"""
        try:
            content_length = int(handler.headers.get('Content-Length', 0))
            body = handler.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))

            role = data.get('role')
            pairing_code = data.get('pairing_code')

            if not role:
                return {'error': 'Role is required'}

            # 生成客户端 ID
            client_id = str(uuid.uuid4())[:8]

            # 生成认证令牌
            auth_token = hashlib.sha256(f"{client_id}:{time.time()}".encode()).hexdigest()[:16]

            # 存储客户端信息
            self.clients[client_id] = {
                'role': role,
                'pairing_code': pairing_code,
                'auth_token': auth_token,
                'messages': [],
                'connected_at': time.time()
            }

            self.auth_tokens[auth_token] = client_id

            print(f"✅ 客户端注册: {client_id} (角色: {role})")

            return {
                'type': 'register_success',
                'client_id': client_id,
                'auth_token': auth_token,
                'pairing_code': pairing_code
            }

        except Exception as e:
            return {'error': str(e)}

    def _handle_poll(self, client_id):
        """处理消息轮询"""
        if client_id not in self.clients:
            return {'error': 'Client not found'}

        client = self.clients[client_id]
        messages = client['messages']
        client['messages'] = []

        return {
            'type': 'messages',
            'messages': messages
        }

    def _handle_relay_http(self, handler):
        """处理 HTTP 中继请求"""
        try:
            content_length = int(handler.headers.get('Content-Length', 0))
            body = handler.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))

            # 从 Authorization 头获取发送者 ID
            auth_header = handler.headers.get('Authorization', '')
            sender_id = None
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
                sender_id = self.auth_tokens.get(token)

            if not sender_id:
                # 尝试从 data 中获取
                sender_id = data.get('sender_id')

            target_id = data.get('target_id')
            is_encrypted = data.get('encrypted', False)
            raw_data = data.get('data', '')

            if not target_id:
                return {'error': 'target_id is required'}

            if target_id not in self.clients:
                return {'error': 'Target client not found'}

            # 转发消息
            relay_msg = {
                'type': 'relay',
                'from_id': sender_id,
                'encrypted': is_encrypted,
                'data': raw_data
            }

            self.clients[target_id]['messages'].append(relay_msg)
            return {'type': 'relay_success'}

        except Exception as e:
            return {'error': str(e)}

    def _handle_disconnect(self, client_id):
        """处理断开连接"""
        if client_id in self.clients:
            client = self.clients[client_id]
            auth_token = client.get('auth_token')
            if auth_token and auth_token in self.auth_tokens:
                del self.auth_tokens[auth_token]
            del self.clients[client_id]
            print(f"❌ 客户端断开: {client_id}")
            return {'type': 'disconnect_success'}
        return {'error': 'Client not found'}

    async def handle_websocket(self, websocket):
        """处理 WebSocket 连接"""
        client_id = None
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    response = await self._process_websocket_message(websocket, data, client_id)

                    if response.get('type') == 'register_success':
                        client_id = response.get('client_id')
                        self.clients[client_id]['websocket'] = websocket

                    await websocket.send(json.dumps(response))

                except json.JSONDecodeError:
                    await websocket.send(json.dumps({
                        'type': 'error',
                        'message': 'Invalid JSON'
                    }))

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if client_id and client_id in self.clients:
                client = self.clients[client_id]
                auth_token = client.get('auth_token')
                if auth_token and auth_token in self.auth_tokens:
                    del self.auth_tokens[auth_token]
                del self.clients[client_id]
                print(f"❌ WebSocket 客户端断开: {client_id}")

    async def _process_websocket_message(self, websocket, data, client_id):
        """处理 WebSocket 消息"""
        msg_type = data.get('type')

        if msg_type == 'register':
            role = data.get('role')
            pairing_code = data.get('pairing_code')

            client_id = str(uuid.uuid4())[:8]
            auth_token = hashlib.sha256(f"{client_id}:{time.time()}".encode()).hexdigest()[:16]

            self.clients[client_id] = {
                'role': role,
                'pairing_code': pairing_code,
                'auth_token': auth_token,
                'messages': [],
                'websocket': websocket,
                'connected_at': time.time()
            }

            self.auth_tokens[auth_token] = client_id

            print(f"✅ WebSocket 客户端注册: {client_id} (角色: {role})")

            return {
                'type': 'register_success',
                'client_id': client_id,
                'auth_token': auth_token,
                'pairing_code': pairing_code
            }

        elif msg_type == 'relay':
            target_id = data.get('target_id')
            is_encrypted = data.get('encrypted', False)
            raw_data = data.get('data', '')

            if target_id not in self.clients:
                return {'type': 'error', 'message': 'Target not found'}

            target_client = self.clients[target_id]

            # 如果目标有 WebSocket 连接，直接发送
            if 'websocket' in target_client:
                try:
                    relay_msg = {
                        'type': 'relay',
                        'from_id': client_id,
                        'encrypted': is_encrypted,
                        'data': raw_data
                    }
                    await target_client['websocket'].send(json.dumps(relay_msg))
                    return {'type': 'relay_success'}
                except:
                    pass

            # 否则添加到消息队列
            relay_msg = {
                'type': 'relay',
                'from_id': client_id,
                'encrypted': is_encrypted,
                'data': raw_data
            }
            target_client['messages'].append(relay_msg)
            return {'type': 'relay_success'}

        elif msg_type == 'ping':
            return {'type': 'pong'}

        return {'type': 'error', 'message': 'Unknown message type'}

    async def start_websocket(self):
        """启动 WebSocket 服务器"""
        if not HAS_WEBSOCKETS:
            return

        async with websockets.serve(self.handle_websocket, self.host, self.port + 1):
            print(f"  📡 WebSocket 服务器: ws://{self.host}:{self.port + 1}")
            await asyncio.Future()

    def start_http(self):
        """启动 HTTP 服务器"""
        server = self
        port = self.port

        class RequestHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                response = server.handle_http_request(self)
                self._send_response(response)

            def do_POST(self):
                response = server.handle_http_request(self)
                self._send_response(response)

            def _send_response(self, response):
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode('utf-8'))

            def log_message(self, format, *args):
                pass  # 禁用日志

        httpd = HTTPServer((self.host, port), RequestHandler)
        print(f"  📡 HTTP 服务器: http://{self.host}:{port}")
        httpd.serve_forever()

    async def start(self):
        """启动服务器"""
        print("=" * 60)
        print("🐕 DogAgent 中继服务器")
        print("=" * 60)
        print()
        print(f"  监听地址: {self.host}:{self.port}")
        print()

        # 启动 HTTP 服务器（在单独线程中）
        http_thread = threading.Thread(target=self.start_http, daemon=True)
        http_thread.start()

        # 启动 WebSocket 服务器
        if HAS_WEBSOCKETS:
            await self.start_websocket()
        else:
            print("  ⚠ WebSocket 不可用，仅支持 HTTP 模式")
            await asyncio.Future()


def main():
    import argparse

    parser = argparse.ArgumentParser(description='DogAgent 中继服务器')
    parser.add_argument('-H', '--host', default='0.0.0.0', help='监听地址')
    parser.add_argument('-p', '--port', type=int, default=8765, help='监听端口')
    args = parser.parse_args()

    server = RelayServer(args.host, args.port)

    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        print("\n服务器已停止")


if __name__ == '__main__':
    main()
