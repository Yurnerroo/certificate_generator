"""Build the standalone app with PyInstaller.

Produces dist/CertificateGenerator/ (a folder with CertificateGenerator.exe
and its files). Distribute that whole folder, zipped. Used by the GitHub
Actions workflow; can also be run locally on Windows:

    pip install -r requirements.txt -r requirements-build.txt
    python scripts/build_exe.py
"""
from __future__ import annotations

import os
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
SEP = os.pathsep  # PyInstaller's --add-data separator (";" on Windows)


def data(src: str, dest: str) -> str:
    return f"--add-data={ROOT / src}{SEP}{dest}"


PyInstaller.__main__.run([
    str(ROOT / "launcher.py"),
    "--name=CertificateGenerator",
    # One folder instead of --onefile: starts faster and antivirus software
    # flags it far less often.
    "--onedir",
    "--console",  # the console window is how the user stops the server
    "--noconfirm",
    "--clean",
    f"--distpath={ROOT / 'dist'}",
    f"--workpath={ROOT / 'build'}",
    f"--specpath={ROOT / 'build'}",
    f"--paths={ROOT}",
    # uvicorn picks its loop/protocol implementations by import string.
    "--collect-submodules=uvicorn",
    "--hidden-import=app.main",
    # Test-only packages; keep them out even if installed in the build env.
    "--exclude-module=numpy",
    "--exclude-module=pymupdf",
    "--exclude-module=fitz",
    "--exclude-module=pytest",
    data("design_assets", "design_assets"),
    data("app/templates", "app/templates"),
    data("app/static", "app/static"),
])
