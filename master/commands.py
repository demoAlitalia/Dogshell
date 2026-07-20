#!/usr/bin/env python3
"""DogAgent Master - Command Builder"""

import uuid
import time
import json


class Command:
    """Represents a command to send to the dog"""

    def __init__(self, text, level=None):
        self.id = str(uuid.uuid4())
        self.text = text
        self.level = level or self._detect_level(text)
        self.created_at = time.time()
        self.status = 'pending'
        self.result = None

    def _detect_level(self, text):
        """Auto-detect command level"""
        # Level 1: Simple commands
        simple = ['坐下', '叫一声', '趴下', '握手', '转圈', '站起',
                   'sit', 'bark', 'down', 'shake', 'spin', 'stand']
        if text.lower() in simple:
            return 1

        # Level 2: Tool commands (file operations, etc)
        tools = ['查看', '运行', '执行', '删除', '移动', '复制',
                 'read', 'run', 'exec', 'delete', 'move', 'copy']
        if any(t in text.lower() for t in tools):
            return 2

        # Level 3: Complex compound commands
        complex_words = ['整理', '分析', '创建', '搜索', '部署',
                        'organize', 'analyze', 'create', 'search', 'deploy']
        if any(w in text.lower() for w in complex_words):
            return 3

        # Level 4: Patrol/surveillance
        patrol = ['巡逻', '监控', '守护', 'patrol', 'monitor', 'guard']
        if any(p in text.lower() for p in patrol):
            return 4

        # Default to level 2
        return 2

    def serialize(self):
        """Serialize command to JSON"""
        return json.dumps({
            'id': self.id,
            'text': self.text,
            'level': self.level,
            'created_at': self.created_at,
        })

    @classmethod
    def deserialize(cls, data):
        """Deserialize command from JSON"""
        obj = json.loads(data)
        cmd = cls(obj['text'], obj.get('level'))
        cmd.id = obj['id']
        cmd.created_at = obj['created_at']
        return cmd

    def __str__(self):
        return f"[L{self.level}] {self.text}"


class CommandBuilder:
    """Builds commands from user input"""

    def build(self, text):
        """Build a command from text"""
        if not text.strip():
            raise ValueError("Empty command")

        # Check for special prefixes
        if text.startswith('/'):
            return self._build_special(text)

        return Command(text)

    def _build_special(self, text):
        """Build special commands"""
        parts = text.split(' ', 1)
        cmd_type = parts[0][1:].lower()
        args = parts[1] if len(parts) > 1 else ''

        if cmd_type == 'patrol':
            return Command(f'巡逻模式 {args}', level=4)
        elif cmd_type == 'find':
            return Command('寻主', level=1)
        elif cmd_type == 'status':
            return Command('状态', level=1)
        else:
            raise ValueError(f"Unknown special command: {cmd_type}")
