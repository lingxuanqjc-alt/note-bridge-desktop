#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
export UV_CACHE_DIR="$PWD/.cache/uv"
uv_command=${UV:-uv}
python_command=${PYTHON:-/usr/bin/python3}

if ! command -v "$uv_command" >/dev/null || ! command -v npm >/dev/null; then
    echo "请先安装 uv、Node.js 和 npm，详见 README-development.md。" >&2
    exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
    "$uv_command" venv --python "$python_command" --no-python-downloads --system-site-packages .venv
fi
if ! .venv/bin/python -c 'import gi; gi.require_version("Gtk", "3.0"); gi.require_version("WebKit2", "4.1"); gi.require_version("Soup", "3.0")'; then
    echo "请安装 Linux 的 Python GTK 和 WebKitGTK 系统包，并用系统 Python 创建包含系统包的 .venv。" >&2
    exit 1
fi

"$uv_command" sync --locked --python .venv/bin/python --no-python-downloads
npm ci --prefix ui --cache .cache/npm --no-fund --no-audit
npm run build --prefix ui
