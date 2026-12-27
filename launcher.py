"""Local PlayCover discovery and USB preflight. Never use a network ADB target."""
import argparse
import os
from pathlib import Path
import plistlib
import shutil
import stat
import subprocess
import sys
from xml.parsers.expat import ExpatError

APPS = Path.home() / 'Library/Containers/io.playcover.PlayCover/Applications'
HSR = 'com.HoYoverse.hkrpgoversea'


def games(folder):
    found = {}
    for bundle in sorted(folder.glob('*.app')):
        try:
            with (bundle / 'Info.plist').open('rb') as stream:
                info = plistlib.load(stream)
        except (OSError, ValueError, plistlib.InvalidFileException, ExpatError):
            continue
        name = info.get('CFBundleExecutable') if isinstance(info, dict) else None
        if not isinstance(name, str) or not name or '/' in name or '\0' in name:
            continue
        executable = bundle / name
        if executable.is_file() and os.access(executable, os.X_OK) and not executable.is_symlink():
            found[bundle.stem] = executable
    return found


def pick_game(found, requested=None):
    if not found:
        raise SystemExit('No runnable games found. Install a game in PlayCover and enable PlayTools.')
    if requested:
        key = requested[:-4] if requested.endswith('.app') else requested
        if key not in found:
            raise SystemExit('Game not found. Run ./Start.command --list-games for installed IDs.')
        return found[key]
    if len(found) == 1:
        return next(iter(found.values()))
    if not sys.stdin.isatty():
        if HSR in found:
            return found[HSR]
        raise SystemExit('Multiple games installed. Select one with --game BUNDLE_ID.')
    choices = list(found)
    for i, key in enumerate(choices, 1):
        print(f'  {i}. {key}')
    default = str(choices.index(HSR) + 1) if HSR in found else ''
    while True:
        try:
            answer = input('Choose a game' + (f' [{default}]' if default else '') + ': ').strip() or default
        except EOFError:
            raise SystemExit('Selection cancelled.') from None
        if answer in map(str, range(1, len(choices) + 1)):
            return found[choices[int(answer) - 1]]
        print('Enter a listed number, or press Ctrl+C to cancel.')


def usb_phone():
    if not shutil.which('adb'):
        raise SystemExit('ADB missing. Run ./Setup.command or install Android SDK Platform-Tools.')
    # Pin the selected USB target for both setup and teardown, even if Wi-Fi ADB is active.
    result = subprocess.run(['adb', '-d', 'get-serialno'], capture_output=True, text=True)
    serial = result.stdout.strip()
    if result.returncode or not serial or serial == 'unknown':
        raise SystemExit('Connect one Android phone by USB, unlock it and allow USB debugging. Check the data cable.')
    result = subprocess.run(['adb', '-s', serial, 'shell', 'pm', 'path', 'com.android.chrome'],
                            capture_output=True, text=True)
    if 'unauthorized' in result.stderr.lower():
        raise SystemExit('Unlock your phone and approve USB debugging for this Mac.')
    if result.returncode or 'package:' not in result.stdout:
        raise SystemExit('Check the USB connection and install or enable Chrome on the phone.')
    return serial


def check_storage(game, containers=None):
    root = containers or Path.home() / 'Library/Containers'
    documents = root / game / 'Data/Documents'
    try:
        entry = documents.lstat()
    except FileNotFoundError:
        return  # A game may create Documents on its first launch.
    except OSError as error:
        raise SystemExit(f'Cannot inspect {game} Documents. Check access and retry.') from error
    if stat.S_ISLNK(entry.st_mode):
        if not documents.is_dir():
            raise SystemExit(f'{game} Documents link is unavailable. Reconnect the drive and retry.')
        if not os.access(documents, os.R_OK | os.W_OK | os.X_OK):
            raise SystemExit(f'{game} Documents is not writable. Check drive permissions and retry.')
        print(f'{game}: linked Documents available.')


def preflight():
    parser = argparse.ArgumentParser(description='PlayCover Touch Bridge v0.2.1 · Android USB')
    parser.add_argument('--game', metavar='BUNDLE_ID', default=os.getenv('PLAYTOUCH_APP'))
    parser.add_argument('--list-games', action='store_true', help='Show installed game IDs and exit')
    parser.add_argument('--check', action='store_true', help='Check dependencies and USB without launching a game')
    args = parser.parse_args()
    found = games(APPS)
    if args.list_games:
        print('\n'.join(found) or 'No runnable PlayCover games found.')
        raise SystemExit(0)
    if os.uname().machine != 'arm64' or sys.platform != 'darwin':
        raise SystemExit('Use an Apple Silicon Mac and run Terminal without Rosetta.')
    for tool in ('clang', 'swiftc'):
        if not shutil.which('xcrun') or subprocess.run(
                ['xcrun', '--find', tool], capture_output=True).returncode:
            raise SystemExit('Install Xcode Command Line Tools with xcode-select --install.')
    serial = usb_phone()
    if not found:
        raise SystemExit('Install a game in PlayCover and enable PlayTools first.')
    if args.check and not args.game:
        for key in found:
            check_storage(key)
        print(f'USB and Chrome ready. Found {len(found)} game(s). Run Start.command to play.')
        raise SystemExit(0)
    game = pick_game(found, args.game)
    check_storage(game.parent.stem)
    print(f'USB and Chrome ready. Selected {game.parent.stem}.')
    if game.parent.stem != HSR:
        print('Experimental game support. Only global Honkai: Star Rail has been verified.')
    if args.check:
        raise SystemExit(0)
    return game, serial
