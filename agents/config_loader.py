"""Shared YAML config loading for agent construction."""
import os

import yaml

CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config"))


def load_yaml(file_name: str) -> dict:
    with open(os.path.join(CONFIG_DIR, file_name), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
