"""Small local config persistence (last-used output folder).

Stored as a gitignored JSON file in the project folder (or next to the
.exe in the packaged build) so the app can
remember where the user last saved certificates, without any external
dependency or database.
"""
from __future__ import annotations

import json
from app.paths import CONFIG_PATH as _CONFIG_PATH


def load_config() -> dict:
    if not _CONFIG_PATH.exists():
        return {}
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_config(data: dict) -> None:
    try:
        with open(_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        # Persisting the last-used folder is a convenience, not critical --
        # never fail certificate generation because of it.
        pass


def get_last_output_folder() -> str:
    return load_config().get("last_output_folder", "")


def set_last_output_folder(path: str) -> None:
    config = load_config()
    config["last_output_folder"] = path
    save_config(config)
