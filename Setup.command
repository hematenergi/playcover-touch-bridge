#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/Library/Android/sdk/platform-tools:${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools:$PATH"
if ! xcode-select -p >/dev/null 2>&1; then
    echo 'Run xcode-select --install in Terminal, finish the installer and reopen Setup.command.'
    exit 1
fi
install_missing() {
    if ! command -v brew >/dev/null; then
        echo "Install $1 from $2, then reopen Setup.command."
        exit 1
    fi
    printf 'Install %s with Homebrew? [y/N] ' "$1"
    read -r answer
    case "$answer" in
        y|Y|yes|YES) brew install "$1" ;;
        *) echo "Skipped. Manual download: $2"; exit 1 ;;
    esac
}
if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
    install_missing python https://www.python.org/downloads/macos/
fi
if ! command -v adb >/dev/null; then
    install_missing android-platform-tools https://developer.android.com/tools/releases/platform-tools
fi
echo 'Connect one unlocked Android phone via USB, enable USB debugging and approve this Mac.'
exec sh ./Start.command --check
