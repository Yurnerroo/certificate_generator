"""Where the app's files live, both from source and inside the packaged .exe.

- RESOURCE_ROOT: read-only bundled files (design_assets/, app/templates/,
  app/static/). From source this is the project folder; inside a PyInstaller
  build it is the bundle's unpack folder (sys._MEIPASS).
- DATA_ROOT: where the app may write its own files (config.json). From
  source this is the project folder; in the .exe it is the folder that holds
  the .exe, so settings survive between runs.
"""
from __future__ import annotations

import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

if FROZEN:
    RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    DATA_ROOT = Path(sys.executable).resolve().parent
else:
    RESOURCE_ROOT = _PROJECT_ROOT
    DATA_ROOT = _PROJECT_ROOT

DESIGN_ASSETS_DIR = RESOURCE_ROOT / "design_assets"
TEMPLATES_DIR = RESOURCE_ROOT / "app" / "templates"
STATIC_DIR = RESOURCE_ROOT / "app" / "static"
CONFIG_PATH = DATA_ROOT / "config.json"
