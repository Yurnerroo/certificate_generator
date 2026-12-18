"""Entry point of the packaged Windows app (CertificateGenerator.exe).

Starts the local web server and opens the form in the default browser.
Closing the console window stops the app.

Also works from source for testing: `python launcher.py`.
Options (used by the CI smoke test):
    --port N        listen on port N instead of the first free port from 8000
    --no-browser    don't open the browser automatically
"""
from __future__ import annotations

import argparse
import socket
import sys
import threading
import webbrowser

HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def _port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, port))
        except OSError:
            return False
    return True


def _find_free_port(start: int) -> int:
    # Prefer 8000 so the address stays familiar; fall back if it's taken
    # (e.g. the app is already open in another window, or another program).
    for port in range(start, start + 50):
        if _port_is_free(port):
            return port
    raise RuntimeError("No free port found")


def _send_logs_to_file() -> None:
    """Keep the console clean: app warnings (e.g. a failed auto-translation,
    which the form already shows) go to a log file next to the app instead."""
    import logging
    from logging.handlers import RotatingFileHandler

    from app.paths import DATA_ROOT

    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
    try:
        handler: logging.Handler = RotatingFileHandler(
            DATA_ROOT / "certificate_generator.log",
            maxBytes=1_000_000, backupCount=1, encoding="utf-8",
        )
    except OSError:
        handler = logging.NullHandler()  # read-only folder: just drop logs
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    # Imported here so argument errors show up instantly, before the
    # (slower) app import.
    import uvicorn

    from app.main import app

    _send_logs_to_file()

    port = args.port or _find_free_port(DEFAULT_PORT)
    url = f"http://{HOST}:{port}"

    print("=" * 60)
    print("  Генератор сертифікатів / Certificate Generator")
    print(f"  Адреса: {url}")
    print("  Не закривайте це вікно, поки працюєте з програмою.")
    print("  Щоб вийти, просто закрийте це вікно.")
    print("=" * 60)

    if not args.no_browser:
        threading.Timer(1.5, webbrowser.open, args=(url,)).start()

    # Pass the app object (not "app.main:app") so it works inside the .exe.
    uvicorn.run(app, host=HOST, port=port, log_level="warning")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        # Keep the console open so the user can read (or photograph) the error.
        print(f"\nПомилка / Error: {exc}")
        input("Натисніть Enter, щоб закрити / Press Enter to close...")
        sys.exit(1)
