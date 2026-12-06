"""Project paths and YAML config loading. Pure Python + PyYAML (TD ships PyYAML too)."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"
DATA = ROOT / "data"
SESSIONS = DATA / "sessions"
MODELS = ROOT / "models"
PRESETS = CONFIG / "presets"


def load_yaml(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def ports() -> dict:
    return load_yaml(CONFIG / "ports.yaml")


def streams_config() -> dict:
    return load_yaml(CONFIG / "streams.yaml")
