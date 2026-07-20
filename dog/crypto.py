#!/usr/bin/env python3
"""
DogAgent 加密模块
从shared.crypto导入，保持向后兼容
"""

import sys
from pathlib import Path

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.crypto import DogAgentCrypto, KeyExchange

__all__ = ['DogAgentCrypto', 'KeyExchange']
