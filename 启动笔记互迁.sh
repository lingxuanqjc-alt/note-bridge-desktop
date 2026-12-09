#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ! -x .venv/bin/python || ! -f ui/dist/index.html ]]; then
    echo "请先运行 scripts/setup-linux.sh 准备 Linux 运行环境。" >&2
    exit 1
fi
exec .venv/bin/python -m note_bridge.app "$@"
