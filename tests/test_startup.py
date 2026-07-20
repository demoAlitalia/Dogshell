#!/usr/bin/env python3

import sys
import os
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

def test_master_startup():
    
    from master.master import DogAgentMaster
    from master.config import MasterConfig

    print("[TEST] Master Startup")

    config = MasterConfig('test_startup_master.json')

    master = DogAgentMaster('test_startup_master.json')
    print("  OK: Master instance created")

    from master.commands import CommandBuilder
    builder = CommandBuilder()
    cmd = builder.build('坐下')
    print(f"  OK: Command built: {cmd}")

    from master.connector import MasterConnector
    connector = MasterConnector(config)
    print("  OK: Connector created")

    code = connector.start_binding()
    print(f"  OK: Binding code: {code}")

    connector.disconnect()
    master.stop()

    if os.path.exists('test_startup_master.json'):
        os.remove('test_startup_master.json')

    print("  OK: Master startup test passed")

def test_dog_startup():
    
    from dog.dog import DogAgentDog
    from dog.config import DogConfig

    print("[TEST] Dog Startup")

    config = DogConfig('test_startup_dog.json')

    dog = DogAgentDog('test_startup_dog.json')
    print("  OK: Dog instance created")

    from dog.core import DogCore
    core = DogCore(dog)
    print("  OK: Core engine created")

    from master.commands import Command
    cmd = Command('坐下', level=1)
    result = core.execute(cmd)
    print(f"  OK: Command executed: {result}")

    cmd = Command('运行 echo hello', level=2)
    result = core.execute(cmd)
    print(f"  OK: Tool command executed: {result}")

    dog.stop()

    if os.path.exists('test_startup_dog.json'):
        os.remove('test_startup_dog.json')

    print("  OK: Dog startup test passed")

def test_command_execution():
    
    from dog.dog import DogAgentDog
    from dog.core import DogCore
    from master.commands import Command

    print("[TEST] Command Execution")

    dog = DogAgentDog('test_exec_dog.json')
    core = DogCore(dog)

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

    cmd = Command('运行 echo test123', level=2)
    result = core.execute(cmd)
    print(f"  OK: 运行 -> {result}")

    cmd = Command('status', level=1)
    result = core.execute(cmd)
    print(f"  OK: status -> {result}")

    dog.stop()

    if os.path.exists('test_exec_dog.json'):
        os.remove('test_exec_dog.json')

    print("  OK: Command execution test passed")

def test_find_master():
    
    from dog.dog import DogAgentDog
    from dog.find_master import FindMaster

    print("[TEST] Find Master")

    dog = DogAgentDog('test_find_dog.json')
    finder = FindMaster(dog)
    print("  OK: FindMaster created")

    result = finder._try_lan()
    print(f"  OK: LAN discovery attempt (result={result})")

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
