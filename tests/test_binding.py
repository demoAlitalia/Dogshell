#!/usr/bin/env python3
"""DogAgent Binding Tests"""

import sys
import os
import json
import tempfile
from pathlib import Path

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_binding_generate():
    """Test binding generation"""
    from master.commands import Command

    # Create a simple command
    cmd = Command("坐下")
    assert cmd.level == 1
    assert cmd.text == "坐下"
    print("  ✓ Command generation")

def test_command_levels():
    """Test command level detection"""
    from master.commands import Command

    # Level 1: Simple commands
    for text in ['坐下', '叫一声', '趴下', '握手']:
        cmd = Command(text)
        assert cmd.level == 1, f"{text} should be level 1"
    print("  ✓ Level 1 commands")

    # Level 2: Tool commands
    for text in ['查看文件', '运行脚本', '执行命令']:
        cmd = Command(text)
        assert cmd.level == 2, f"{text} should be level 2"
    print("  ✓ Level 2 commands")

    # Level 3: Compound commands
    for text in ['整理桌面', '分析数据', '创建项目']:
        cmd = Command(text)
        assert cmd.level == 3, f"{text} should be level 3"
    print("  ✓ Level 3 commands")

    # Level 4: Patrol commands
    for text in ['巡逻', '监控', '守护']:
        cmd = Command(text)
        assert cmd.level == 4, f"{text} should be level 4"
    print("  ✓ Level 4 commands")

def test_command_serialize():
    """Test command serialization"""
    from master.commands import Command

    cmd = Command("测试命令")
    serialized = cmd.serialize()
    deserialized = Command.deserialize(serialized)

    assert deserialized.text == cmd.text
    assert deserialized.level == cmd.level
    assert deserialized.id == cmd.id
    print("  ✓ Command serialization")

def test_config():
    """Test configuration"""
    from master.config import MasterConfig

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        config_path = f.name

    try:
        config = MasterConfig(config_path)
        assert config.get('mode') == 'auto'
        assert config.get('lan_port') == 17720

        config.set_mode('lan')
        assert config.get('mode') == 'lan'

        print("  ✓ Configuration")
    finally:
        os.unlink(config_path)

def main():
    print("Binding Tests:")
    test_binding_generate()
    test_command_levels()
    test_command_serialize()
    test_config()
    print("All binding tests passed!")

if __name__ == '__main__':
    main()
