#!/usr/bin/env python3

import uuid
import time
import json

class Command:
    

    def __init__(self, text, level=None):
        self.id = str(uuid.uuid4())
        self.text = text
        self.level = level or self._detect_level(text)
        self.created_at = time.time()
        self.status = 'pending'
        self.result = None

    def _detect_level(self, text):
        

        simple = ['坐下', '叫一声', '趴下', '握手', '转圈', '站起',
                   'sit', 'bark', 'down', 'shake', 'spin', 'stand']
        if text.lower() in simple:
            return 1

        tools = ['查看', '运行', '执行', '删除', '移动', '复制',
                 'read', 'run', 'exec', 'delete', 'move', 'copy']
        if any(t in text.lower() for t in tools):
            return 2

        complex_words = ['整理', '分析', '创建', '搜索', '部署',
                        'organize', 'analyze', 'create', 'search', 'deploy']
        if any(w in text.lower() for w in complex_words):
            return 3

        patrol = ['巡逻', '监控', '守护', 'patrol', 'monitor', 'guard']
        if any(p in text.lower() for p in patrol):
            return 4

        return 2

    def serialize(self):
        
        return json.dumps({
            'id': self.id,
            'text': self.text,
            'level': self.level,
            'created_at': self.created_at,
        })

    @classmethod
    def deserialize(cls, data):
        
        obj = json.loads(data)
        cmd = cls(obj['text'], obj.get('level'))
        cmd.id = obj['id']
        cmd.created_at = obj['created_at']
        return cmd

    def __str__(self):
        return f"[L{self.level}] {self.text}"

class CommandBuilder:
    

    def build(self, text):
        
        if not text.strip():
            raise ValueError("Empty command")

        if text.startswith('/'):
            return self._build_special(text)

        return Command(text)

    def _build_special(self, text):
        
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
