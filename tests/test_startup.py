#!/usr/bin/env python3
"""Test program startup and basic functionality"""

import sys
import os
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_master_startup():
    """Test master can start and stop cleanly"""
    from master.master import DogAgentMaster
    from master.config import MasterConfig

    print("[TEST] Master Startup")

    # Create config
    config = MasterConfig('test_startup_master.json')

    # Create master instance
    master = DogAgentMaster('test_startup_master.json')
    print("  OK: Master instance created")

    # Test command building
    from master.commands import CommandBuilder
    builder = CommandBuilder()
    cmd = builder.build('坐下')
    print(f"  OK: Command built: {cmd}")

    # Test connector
    from master.connector import MasterConnector
    connector = MasterConnector(config)
    print("  OK: Connector created")

    # Test binding start
    code = connector.start_binding()
    print(f"  OK: Binding code: {code}")

    # Cleanup
    connector.disconnect()
    master.stop()

    if os.path.exists('test_startup_master.json'):
        os.remove('test_startup_master.json')

    print("  OK: Master startup test passed")


def test_dog_startup():
    """Test dog can start and stop cleanly"""
    from dog.dog import DogAgentDog
    from dog.config import DogConfig

    print("[TEST] Dog Startup")

    # Create config
    config = DogConfig('test_startup_dog.json')

    # Create dog instance
    dog = DogAgentDog('test_startup_dog.json')
    print("  OK: Dog instance created")

    # Test core
    from dog.core import DogCore
    core = DogCore(dog)
    print("  OK: Core engine created")

    # Test command execution
    from master.commands import Command
    cmd = Command('坐下', level=1)
    result = core.execute(cmd)
    print(f"  OK: Command executed: {result}")

    # Test tool command
    cmd = Command('运行 echo hello', level=2)
    result = core.execute(cmd)
    print(f"  OK: Tool command executed: {result}")

    # Cleanup
    dog.stop()

    if os.path.exists('test_startup_dog.json'):
        os.remove('test_startup_dog.json')

    print("  OK: Dog startup test passed")


def test_command_execution():
    """Test various command executions"""
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import Command

    print("[TEST] Command Execution")

    dog = DogAgentDog('test_exec_dog.json')
    core = DogCore(dog)

    # Test Level 1 commands
    commands = [
        ('坐下', 'L1'),
        ('叫一声', 'L1'),
        ('趴下', 'L1'),
        ('握手', 'L1'),
        ('转圈', 'L1'),
        ('站起', 'L1'),
    ]

    for text, level in commands:
        cmd = Command(text, level=1)
        result = core.execute(cmd)
        print(f"  OK: {text} -> {result}")

    # Test Level 2 commands
    cmd = Command('运行 echo test123', level=2)
    result = core.execute(cmd)
    print(f"  OK: 运行 -> {result}")

    # Test status command
    cmd = Command('status', level=1)
    result = core.execute(cmd)
    print(f"  OK: status -> {result}")

    # Cleanup
    dog.stop()

    if os.path.exists('test_exec_dog.json'):
        os.remove('test_exec_dog.json')

    print("  OK: Command execution test passed")


def test_find_master():
    """Test find master functionality"""
    from dog.dog import DogAgentDog
    from dog.find_master import FindMaster

    print("[TEST] Find Master")

    dog = DogAgentDog('test_find_dog.json')
    finder = FindMaster(dog)
    print("  OK: FindMaster created")

    # Test LAN discovery (should not crash)
    result = finder._try_lan()
    print(f"  OK: LAN discovery attempt (result={result})")

    # Cleanup
    dog.stop()

    if os.path.exists('test_find_dog.json'):
        os.remove('test_find_dog.json')

    print("  OK: Find master test passed")


def main():
    print("=" * 50)
    print("DogAgent Startup Test")
    print("=" * 50)
    print()

    tests = [
        test_master_startup,
        test_dog_startup,
        test_command_execution,
        test_find_master,
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
        print()

    print("=" * 50)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 50)

    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
