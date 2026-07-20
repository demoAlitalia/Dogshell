#!/usr/bin/env python3
"""DogAgent Master - Configuration"""

import os
import json
from pathlib import Path


class MasterConfig:
    """Master configuration manager"""

    DEFAULT_CONFIG = {
        'mode': 'auto',
        'relay_url': 'wss://relay.dogagent.io:8443',
        'binding_path': None,
        'lan_port': 17720,
        'tcp_port': 17721,
        'command_timeout': 30,
        'heartbeat_interval': 5,
    }

    def __init__(self, config_path=None):
        self.config_dir = Path.home() / '.dogagent'
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.config_path = config_path or str(self.config_dir / 'master_config.json')
        self.binding_path = str(self.config_dir / 'binding.enc')

        self.config = self._load_config()

    def _load_config(self):
        """Load config from file"""
        config = self.DEFAULT_CONFIG.copy()

        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    loaded = json.load(f)
                    config.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass

        return config

    def save(self):
        """Save config to file"""
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)

    def has_binding(self):
        """Check if binding exists"""
        return os.path.exists(self.binding_path)

    def save_binding(self, binding_info):
        """Save binding info"""
        binding_file = self.config_dir / 'master_binding.json'
        with open(binding_file, 'w') as f:
            json.dump(binding_info, f, indent=2)

    def clear_binding(self):
        """Clear binding"""
        binding_file = self.config_dir / 'master_binding.json'
        if os.path.exists(binding_file):
            os.remove(binding_file)

    def set_mode(self, mode):
        """Set connection mode"""
        self.config['mode'] = mode
        self.save()

    def set_relay_url(self, url):
        """Set relay URL"""
        self.config['relay_url'] = url
        self.save()

    def get(self, key, default=None):
        """Get config value"""
        return self.config.get(key, default)

    def set(self, key, value):
        """Set config value"""
        self.config[key] = value
        self.save()
