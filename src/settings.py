"""保存用户上次选择的路径。"""

from __future__ import annotations

import json
from pathlib import Path

import config

SETTINGS_FILE = config.DATA_DIR / "settings.json"


def load_settings() -> dict:
    if not SETTINGS_FILE.exists():
        return {}
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_settings(**kwargs) -> None:
    config.ensure_dirs()
    data = load_settings()
    for key, value in kwargs.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = str(value)
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_image_root() -> Path | None:
    env = config.IMAGE_ROOT_DIR
    if env:
        p = Path(env)
        if p.is_dir():
            return p
    saved = load_settings().get("image_root")
    if saved:
        p = Path(saved)
        if p.is_dir():
            return p
    return None


def get_last_excel() -> Path | None:
    saved = load_settings().get("excel_file")
    if saved:
        p = Path(saved)
        if p.is_file():
            return p
    return None
