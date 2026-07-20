#!/usr/bin/env python3

import os
import sys
import time
import json
import subprocess
import platform
from pathlib import Path

class DogCore:
    

    def __init__(self, dog):
        self.dog = dog
        self.connector = dog.connector
        self.commands = {

            '坐下': self._cmd_sit,
            '叫一声': self._cmd_bark,
            '汪汪': self._cmd_bark,
            '趴下': self._cmd_down,
            '握手': self._cmd_shake,
            '转圈': self._cmd_spin,
            '站起': self._cmd_stand,
            'status': self._cmd_status,

            '查看': self._cmd_read,
            '运行': self._cmd_run,
            '执行': self._cmd_exec,
            '删除': self._cmd_delete,
            '移动': self._cmd_move,
            '复制': self._cmd_copy,
            'read': self._cmd_read,
            'run': self._cmd_run,
            'exec': self._cmd_exec,
            'delete': self._cmd_delete,

            '整理': self._cmd_organize,
            '分析': self._cmd_analyze,
            '创建': self._cmd_create,
            '搜索': self._cmd_search,
            'organize': self._cmd_organize,
            'analyze': self._cmd_analyze,
            'create': self._cmd_create,
            'search': self._cmd_search,

            '巡逻': self._cmd_patrol,
            '监控': self._cmd_monitor,
            '守护': self._cmd_guard,
            'patrol': self._cmd_patrol,
            'monitor': self._cmd_monitor,
        }

        self.patrol_active = False
        self.patrol_thread = None

    def run(self):
        
        while self.dog.running:

            if self.connector.has_command():
                cmd = self.connector.get_command()
                result = self.execute(cmd)
                self.connector.send_result(result)

            if self.connector.is_connected():
                self.connector.send_heartbeat()

            time.sleep(0.1)

    def execute(self, command):
        
        try:

            parts = command.text.split(' ', 1)
            cmd_type = parts[0]
            args = parts[1] if len(parts) > 1 else ''

            handler = self.commands.get(cmd_type)
            if handler:
                return handler(args)

            if command.level >= 3:
                return self._ai_execute(command)

            return f"未知命令: {cmd_type}"

        except Exception as e:
            return f"执行错误: {str(e)}"

    def _cmd_sit(self, args):
        return "🐕 坐下了！汪！"

    def _cmd_bark(self, args):
        return "🐕 汪汪汪！"

    def _cmd_down(self, args):
        return "🐕 趴下了，等待下一个指令"

    def _cmd_shake(self, args):
        return "🐕 伸出爪子，握手！"

    def _cmd_spin(self, args):
        return "🐕 转了一个圈！"

    def _cmd_stand(self, args):
        return "🐕 站起来了！"

    def _cmd_status(self, args):
        info = {
            'platform': platform.system(),
            'hostname': platform.node(),
            'status': '忠诚守候中',
            'uptime': time.time() - self.dog.config.get('start_time', time.time()),
        }
        return json.dumps(info, ensure_ascii=False)

    def _cmd_read(self, args):
        
        if not args:
            return "请指定要查看的文件路径"
        try:
            path = Path(args).expanduser()
            if path.exists():
                content = path.read_text(encoding='utf-8')
                if len(content) > 1000:
                    content = content[:1000] + "\n... (truncated)"
                return content
            else:
                return f"文件不存在: {args}"
        except Exception as e:
            return f"读取失败: {str(e)}"

    def _cmd_run(self, args):
        
        if not args:
            return "请指定要运行的命令"
        try:

            if platform.system() == 'Windows':
                cmd = f'chcp 65001 >nul && {args}'
            else:
                cmd = args

            result = subprocess.run(
                cmd, shell=True, capture_output=True, timeout=30,
                encoding='utf-8',
                errors='replace'
            )
            output = (result.stdout or '') + (result.stderr or '')
            if len(output) > 1000:
                output = output[:1000] + "\n... (truncated)"
            return output.strip() if output else "命令执行完成（无输出）"
        except subprocess.TimeoutExpired:
            return "命令执行超时（30秒）"
        except Exception as e:
            return f"执行失败: {str(e)}"

    def _cmd_exec(self, args):
        
        return self._cmd_run(args)

    def _cmd_delete(self, args):
        
        if not args:
            return "请指定要删除的文件"
        try:
            path = Path(args).expanduser()
            if path.exists():
                path.unlink()
                return f"已删除: {args}"
            else:
                return f"文件不存在: {args}"
        except Exception as e:
            return f"删除失败: {str(e)}"

    def _cmd_move(self, args):
        
        parts = args.split()
        if len(parts) < 2:
            return "用法: 移动 <源路径> <目标路径>"
        try:
            src = Path(parts[0]).expanduser()
            dst = Path(parts[1]).expanduser()
            src.rename(dst)
            return f"已移动: {parts[0]} -> {parts[1]}"
        except Exception as e:
            return f"移动失败: {str(e)}"

    def _cmd_copy(self, args):
        
        parts = args.split()
        if len(parts) < 2:
            return "用法: 复制 <源路径> <目标路径>"
        try:
            import shutil
            src = Path(parts[0]).expanduser()
            dst = Path(parts[1]).expanduser()
            shutil.copy2(src, dst)
            return f"已复制: {parts[0]} -> {parts[1]}"
        except Exception as e:
            return f"复制失败: {str(e)}"

    def _cmd_organize(self, args):
        
        return "🐕 正在整理文件系统...（此功能需要AI支持）"

    def _cmd_analyze(self, args):
        
        return "🐕 正在分析...（此功能需要AI支持）"

    def _cmd_create(self, args):
        
        return "🐕 正在创建...（此功能需要AI支持）"

    def _cmd_search(self, args):
        
        return "🐕 正在搜索...（此功能需要AI支持）"

    def _ai_execute(self, command):
        

        return f"🐕 收到复杂指令: {command.text}\n需要AI引擎支持才能执行此类指令"

    def _cmd_patrol(self, args):
        
        self.patrol_active = not self.patrol_active
        if self.patrol_active:
            return "🐕 进入巡逻模式，将持续监控并报告异常！"
        else:
            return "🐕 退出巡逻模式"

    def _cmd_monitor(self, args):
        
        return self._cmd_patrol(args)

    def _cmd_guard(self, args):
        
        return self._cmd_patrol(args)
