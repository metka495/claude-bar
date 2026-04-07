from __future__ import annotations

import json
import os
from pathlib import Path

from .models import AppConfig


APP_DIR_NAME = "claude-bar"


def _xdg_path(env_name: str, fallback: str) -> Path:
    value = Path.home() / fallback
    if env_name in os.environ:
        value = Path(os.environ[env_name])
    return value / APP_DIR_NAME


def get_default_config_path() -> Path:
    return _xdg_path("XDG_CONFIG_HOME", ".config") / "config.json"


def get_default_database_path() -> Path:
    return _xdg_path("XDG_DATA_HOME", ".local/share") / "history.db"


def ensure_runtime_dirs(config: AppConfig) -> None:
    if config.config_path is not None:
        config.config_path.parent.mkdir(parents=True, exist_ok=True)
    if config.database_path is not None:
        config.database_path.parent.mkdir(parents=True, exist_ok=True)


def load_config() -> AppConfig:
    config = AppConfig()
    config_path = get_default_config_path()
    db_path = get_default_database_path()
    config.config_path = config_path
    config.database_path = db_path

    if not config_path.exists():
        return config

    data = json.loads(config_path.read_text(encoding="utf-8"))
    for field in (
        "host",
        "port",
        "shared_secret",
        "toast_duration_ms",
        "mark_read_on_detail_open",
        "max_history_items",
        "start_minimized_to_tray",
    ):
        if field in data:
            setattr(config, field, data[field])

    return config
