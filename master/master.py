#!/usr/bin/env python3
"""DogAgent Master - 主人端入口"""

import os
import sys
import platform
import json
import time
import signal
import asyncio
import argparse
from pathlib import Path

# Windows 终端编码修复
if platform.system() == 'Windows':
    import subprocess
    subprocess.run('chcp 65001', shell=True, capture_output=True)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add parent dir for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from master.ui import MasterUI
from master.commands import CommandBuilder
from master.config import MasterConfig
from master.connector import MasterConnector


class DogAgentMaster:
    def __init__(self, config_path=None):
        self.config = MasterConfig(config_path)
        self.connector = MasterConnector(self.config)
        self.command_builder = CommandBuilder()
        self.ui = MasterUI(self)
        self.running = False

    def start(self):
        """Start the master application"""
        self.running = True
        signal.signal(signal.SIGINT, self._signal_handler)

        # Check if binding exists
        if not self.config.has_binding():
            self.ui.show_binding_required()
            self._do_binding()
        else:
            self.ui.show_welcome()

        # Start main loop
        try:
            self.ui.run()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def _do_binding(self):
        """Perform the binding ceremony"""
        pairing_code = self.connector.start_binding()
        self.ui.show_pairing_code(pairing_code)

        # Wait for dog to connect
        while self.running:
            if self.connector.wait_for_dog(30):
                self.ui.show_binding_success()
                self.config.save_binding(self.connector.binding_info)
                return True
            self.ui.show_waiting()

        return False

    def send_command(self, command_text):
        """Send a command to the dog"""
        if not self.connector.is_connected():
            self.ui.show_error("Dog is not connected!")
            return False

        cmd = self.command_builder.build(command_text)
        success = self.connector.send_command(cmd)

        if success:
            self.ui.show_command_sent(cmd)
            # Wait for result
            result = self.connector.wait_result(timeout=30)
            if result:
                self.ui.show_result(result)
            else:
                self.ui.show_error("Command timed out")
        else:
            self.ui.show_error("Failed to send command")

        return success

    def get_status(self):
        """Get dog status"""
        return self.connector.get_status()

    def find_dog(self):
        """Find/search for the dog"""
        return self.connector.find_dog()

    def stop(self):
        """Stop the application"""
        self.running = False
        self.connector.disconnect()
        self.ui.cleanup()

    def _signal_handler(self, signum, frame):
        self.stop()
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description='DogAgent Master - 忠诚伙伴主人端')
    parser.add_argument('-c', '--config', help='Config file path')
    parser.add_argument('-b', '--bind', action='store_true', help='Force re-binding')
    parser.add_argument('-m', '--mode', choices=['lan', 'cloud', 'p2p', 'auto'],
                        default='auto', help='Connection mode')
    parser.add_argument('--relay', help='Cloud relay URL')
    args = parser.parse_args()

    master = DogAgentMaster(args.config)

    if args.bind:
        master.config.clear_binding()

    if args.mode:
        master.config.set_mode(args.mode)

    if args.relay:
        master.config.set_relay_url(args.relay)

    master.start()


if __name__ == '__main__':
    main()
