#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/Library/Android/sdk/platform-tools:${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools:$PATH"
if ! xcode-select -p >/dev/null 2>&1; then
    echo 'Run xcode-select --install in Terminal, then reopen Start.command.'
    exit 1
fi
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
    echo 'Python 3.8+ is required. Run Setup.command first.'
    exit 1
fi
exec python3 host.py "$@"
