---
name: playcover-touch-bridge
description: Adapt and run PlayCover Touch Bridge for a different PlayCover game. Covers choosing a local game by bundle ID, launching so PlayTools and the bridge library are in the game process, and verifying with the built-in self check. Use when setting this bridge up for any PlayCover title, or when the bridge fails to attach to a game.
---

# PlayCover Touch Bridge — adaptation skill

The bridge turns an Android phone into a real multi-touch touchscreen for a
PlayCover game: the Mac streams the game window to Chrome on the phone, and
each finger is fed back as an independent touch through PlayTools' own touch
engine. It does not patch the game or PlayTools.

Verified end-to-end with Honkai: Star Rail
(`com.HoYoverse.hkrpgoversea.app`) on PlayCover 3.1.0. Other titles are experimental.

## Prerequisites

Use an Apple Silicon Mac with PlayCover, a game with PlayTools enabled, and
an unlocked Android phone with Chrome and USB debugging authorized. Run
`./Setup.command` to check the developer tools, Python, ADB and the phone.

## Find your game

Run `./Start.command --list-games` and use a printed ID with
`./Start.command --game BUNDLE_ID`. Alternatively set `PLAYTOUCH_APP`.
The launcher reads CFBundleExecutable from Info.plist. Do not hardcode
a path or edit the process check. Quit the previous game before switching.

## Run

1. Quit the game if it is open in PlayCover. The bridge must launch the
   game itself so the DYLD library and PlayTools are in the process;
   touches cannot be attached to a game that was opened normally.
2. Double-click `Start.command`, select a game if prompted and leave Terminal open.
   It builds the native parts if needed, launches the game, serves
   127.0.0.1:19470, sets up ADB reverse, and opens Chrome on the phone
   with the session token in the URL.
3. On the phone, tap **Fullscreen** and hold it in landscape.
4. Stop with Ctrl+C in the bridge Terminal.

## Verify

- With the bridge active: `python3 self_check.py` (transport and
  authentication checks; it sends no game touches).
- In the Stream panel on the phone, enable **Touch markers on Mac**:
  touches on the phone should appear as numbered markers over the game
  window on the Mac, and the game should react to each finger
  independently (for example, virtual stick and camera at the same time).

## Troubleshooting

- `OSError: [Errno 48] Address already in use` when starting: a previous
  bridge host is still running and holding port 19470. Quit the game,
  stop the old host process (`host.py`), then start again.
- "PlayTools touch API unavailable": the game was not launched by the
  bridge, or PlayTools is disabled for this game in PlayCover. Quit the
  game, enable PlayTools for it, and relaunch through `Start.command`.
- Phone shows no video: confirm the game window is the foreground window
  and that the launching terminal has macOS Screen Recording permission.
- Changing the game's window orientation or aspect ratio requires a
  bridge restart.

## Do not change

- The session token flow (token is generated per session, stored in
  `build/session.json`, and passed to the phone in the URL fragment).
  Never commit or share `build/session.json`.
- The heartbeat release: closing the page or losing the phone connection
  must release all touches. Do not make touches sticky.
- The loopback binding: the server listens on 127.0.0.1 only; USB access
  goes through ADB reverse. Do not expose it on the LAN.
