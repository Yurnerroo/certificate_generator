#!/usr/bin/env bash
# Sets up (if needed) and starts the Certificate Generator.
# No pre-installed Python is required: a private copy of "uv" (a small,
# self-contained Python manager) is downloaded into .uv/ on first run, and
# uv in turn downloads Python and the app's dependencies. Nothing is
# installed system-wide and no admin rights are needed.
set -euo pipefail
cd "$(dirname "$0")"

UV_VERSION="0.11.32"
PY_VERSION="3.12"
TOOLS_DIR="$PWD/.uv"
UV="$TOOLS_DIR/bin/uv"

# Keep uv's Python downloads inside this folder, and never use whatever
# Python happens to be on the system (it may be too old or broken).
export UV_PYTHON_INSTALL_DIR="$TOOLS_DIR/python"
export UV_PYTHON_PREFERENCE="only-managed"

download() {
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$1" -o "$2"
    elif command -v wget >/dev/null 2>&1; then
        wget -q "$1" -O "$2"
    else
        echo "Neither curl nor wget is available to download files." >&2
        return 1
    fi
}

if [ ! -x "$UV" ]; then
    case "$(uname -s)-$(uname -m)" in
        Darwin-arm64)               TARGET="aarch64-apple-darwin" ;;
        Darwin-x86_64)              TARGET="x86_64-apple-darwin" ;;
        Linux-x86_64)               TARGET="x86_64-unknown-linux-gnu" ;;
        Linux-aarch64|Linux-arm64)  TARGET="aarch64-unknown-linux-gnu" ;;
        *)
            echo "Unsupported system: $(uname -s) $(uname -m)" >&2
            exit 1
            ;;
    esac

    echo "First run: downloading the Python manager (uv $UV_VERSION, one-time)..."
    mkdir -p "$TOOLS_DIR/bin"
    ARCHIVE="$TOOLS_DIR/uv.tar.gz"
    if ! download "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$TARGET.tar.gz" "$ARCHIVE"; then
        echo
        echo "Download failed. Check your internet connection and run this script again."
        exit 1
    fi
    # The archive holds a single folder "uv-<target>/" with the uv binaries.
    tar -xzf "$ARCHIVE" -C "$TOOLS_DIR/bin" --strip-components=1
    rm -f "$ARCHIVE"
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "Setting up Python $PY_VERSION (one-time, may take a minute)..."
    rm -rf .venv
    "$UV" venv --quiet --python "$PY_VERSION" .venv
fi

echo "Installing dependencies..."
if ! "$UV" pip install --quiet --python .venv/bin/python -r requirements.txt; then
    echo
    echo "Dependency installation failed. Re-running with full output so you can see why:"
    echo
    "$UV" pip install --python .venv/bin/python -r requirements.txt || true
    echo
    echo "A common cause is no internet access or a network that blocks pypi.org."
    exit 1
fi

open_browser() {
    sleep 2
    URL="http://127.0.0.1:8000"
    if command -v open >/dev/null 2>&1; then
        open "$URL"
    elif command -v xdg-open >/dev/null 2>&1; then
        xdg-open "$URL"
    else
        echo "Please open $URL in your browser."
    fi
}

echo "Starting Certificate Generator at http://127.0.0.1:8000 ..."
open_browser &
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
