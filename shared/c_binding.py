#!/usr/bin/env python3

import sys
import ctypes
import platform
from pathlib import Path
from typing import Optional, Callable, Any

COMMAND_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
RESULT_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_bool, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p)
STATUS_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_int, ctypes.c_void_p)
CONNECT_CALLBACK = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_void_p)

class DogAgentCLibrary:
    

    def __init__(self):
        self.lib = None
        self.ctx = None
        self._load_library()

    def _load_library(self):
        
        lib_name = 'dogagent'
        if sys.platform == 'win32':
            lib_name = 'dogagent.dll'
        elif sys.platform == 'darwin':
            lib_name = 'libdogagent.dylib'
        else:
            lib_name = 'libdogagent.so'

        search_paths = [
            Path(__file__).parent.parent / 'build' / lib_name,
            Path(__file__).parent.parent / 'core' / lib_name,
            Path('/usr/local/lib') / lib_name,
        ]

        for path in search_paths:
            if path.exists():
                try:
                    self.lib = ctypes.CDLL(str(path))
                    self._setup_functions()
                    return
                except OSError:
                    continue

        self.lib = None

    def _setup_functions(self):
        
        if not self.lib:
            return

        self.lib.dogagent_init.argtypes = [ctypes.c_int]
        self.lib.dogagent_init.restype = ctypes.c_void_p

        self.lib.dogagent_set_mode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.dogagent_set_mode.restype = None

        self.lib.dogagent_set_relay_url.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        self.lib.dogagent_set_relay_url.restype = None

        self.lib.dogagent_set_command_callback.argtypes = [ctypes.c_void_p, COMMAND_CALLBACK, ctypes.c_void_p]
        self.lib.dogagent_set_command_callback.restype = None

        self.lib.dogagent_set_result_callback.argtypes = [ctypes.c_void_p, RESULT_CALLBACK, ctypes.c_void_p]
        self.lib.dogagent_set_result_callback.restype = None

        self.lib.dogagent_set_status_callback.argtypes = [ctypes.c_void_p, STATUS_CALLBACK, ctypes.c_void_p]
        self.lib.dogagent_set_status_callback.restype = None

        self.lib.dogagent_set_connect_callback.argtypes = [ctypes.c_void_p, CONNECT_CALLBACK, ctypes.c_void_p]
        self.lib.dogagent_set_connect_callback.restype = None

        self.lib.dogagent_start_binding.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t]
        self.lib.dogagent_start_binding.restype = ctypes.c_int

        self.lib.dogagent_connect.argtypes = [ctypes.c_void_p]
        self.lib.dogagent_connect.restype = ctypes.c_int

        self.lib.dogagent_send_command.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        self.lib.dogagent_send_command.restype = ctypes.c_int

        self.lib.dogagent_send_result.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool, ctypes.c_char_p, ctypes.c_char_p]
        self.lib.dogagent_send_result.restype = ctypes.c_int

        self.lib.dogagent_get_status.argtypes = [ctypes.c_void_p]
        self.lib.dogagent_get_status.restype = ctypes.c_int

        self.lib.dogagent_run.argtypes = [ctypes.c_void_p]
        self.lib.dogagent_run.restype = None

        self.lib.dogagent_cleanup.argtypes = [ctypes.c_void_p]
        self.lib.dogagent_cleanup.restype = None

    @property
    def available(self) -> bool:
        
        return self.lib is not None

    def init(self, role: int) -> bool:
        
        if not self.lib:
            return False
        self.ctx = self.lib.dogagent_init(role)
        return self.ctx is not None

    def set_mode(self, mode: int):
        
        if self.lib and self.ctx:
            self.lib.dogagent_set_mode(self.ctx, mode)

    def set_relay_url(self, url: str):
        
        if self.lib and self.ctx:
            self.lib.dogagent_set_relay_url(self.ctx, url.encode('utf-8'))

    def set_command_callback(self, callback: Callable):
        
        if self.lib and self.ctx:

            def c_callback(cmd_text, cmd_level, user_data):
                callback(cmd_text.decode('utf-8'), cmd_level)
            self._command_cb = COMMAND_CALLBACK(c_callback)
            self.lib.dogagent_set_command_callback(self.ctx, self._command_cb, None)

    def set_result_callback(self, callback: Callable):
        
        if self.lib and self.ctx:
            def c_callback(cmd_id, success, result, error, user_data):
                callback(cmd_id.decode('utf-8'), success, result.decode('utf-8'), error.decode('utf-8'))
            self._result_cb = RESULT_CALLBACK(c_callback)
            self.lib.dogagent_set_result_callback(self.ctx, self._result_cb, None)

    def set_connect_callback(self, callback: Callable):
        
        if self.lib and self.ctx:
            def c_callback(peer_ip, user_data):
                callback(peer_ip.decode('utf-8'))
            self._connect_cb = CONNECT_CALLBACK(c_callback)
            self.lib.dogagent_set_connect_callback(self.ctx, self._connect_cb, None)

    def start_binding(self) -> Optional[str]:
        
        if not self.lib or not self.ctx:
            return None
        code_buf = ctypes.create_string_buffer(7)
        if self.lib.dogagent_start_binding(self.ctx, code_buf, 6) == 0:
            return code_buf.value.decode('utf-8')
        return None

    def connect(self) -> bool:
        
        if not self.lib or not self.ctx:
            return False
        return self.lib.dogagent_connect(self.ctx) == 0

    def send_command(self, command: str) -> bool:
        
        if not self.lib or not self.ctx:
            return False
        return self.lib.dogagent_send_command(self.ctx, command.encode('utf-8')) == 0

    def send_result(self, command_id: str, success: bool, result: str, error: str = '') -> bool:
        
        if not self.lib or not self.ctx:
            return False
        return self.lib.dogagent_send_result(
            self.ctx,
            command_id.encode('utf-8'),
            success,
            result.encode('utf-8'),
            error.encode('utf-8')
        ) == 0

    def get_status(self) -> int:
        
        if not self.lib or not self.ctx:
            return 0
        return self.lib.dogagent_get_status(self.ctx)

    def run(self):
        
        if self.lib and self.ctx:
            self.lib.dogagent_run(self.ctx)

    def cleanup(self):
        
        if self.lib and self.ctx:
            self.lib.dogagent_cleanup(self.ctx)
            self.ctx = None

_c_lib: Optional[DogAgentCLibrary] = None

def get_c_library() -> DogAgentCLibrary:
    
    global _c_lib
    if _c_lib is None:
        _c_lib = DogAgentCLibrary()
    return _c_lib

def is_c_available() -> bool:
    
    return get_c_library().available
