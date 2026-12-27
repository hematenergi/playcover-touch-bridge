<p align="center">
  <a href="https://github.com/PlayCover/PlayCover"><img src="site/assets/playcover-logo.png" width="88" height="88" align="middle" alt="PlayCover logo"></a>
  &nbsp;&nbsp; × &nbsp;&nbsp;
  <a href="https://hematenergi.github.io/playcover-touch-bridge/"><img src="site/favicon.svg" width="88" height="88" align="middle" alt="PlayCover Touch Bridge logo"></a>
</p>

<h1 align="center">PlayCover Touch Bridge</h1>

<p align="center">Use your Android touchscreen to control PlayCover games on Mac, with independent multitouch and game video over USB.</p>

<p align="center">
  <a href="https://github.com/hematenergi/playcover-touch-bridge/releases/download/v0.2.1/PlayCover-Touch-Bridge-v0.2.1.zip">Download v0.2.1</a> ·
  <a href="https://hematenergi.github.io/playcover-touch-bridge/#demo">Watch 30 seconds</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#compatibility">Compatibility</a> ·
  <a href="https://github.com/hematenergi/playcover-touch-bridge/issues">Report an issue</a>
</p>

![Honkai: Star Rail running on Mac with numbered touch markers from Android](site/assets/multitouch.webp)

Each finger reaches [PlayTools](https://github.com/PlayCover/PlayTools) as a separate touch inside the iOS game. Hold a virtual stick with one finger and move the camera with another. Android Chrome displays the game and sends touch input; there is no Android app to install.

An independent community project for [PlayCover](https://github.com/PlayCover/PlayCover), developed and tested with **Honkai: Star Rail**. Use your existing PlayCover installation. Version 0.2 lets you choose an installed game at launch. Other games are experimental.

## Compatibility

| Component | Tested with |
| --- | --- |
| Mac | Apple Silicon |
| PlayCover | 3.1.0 with PlayTools |
| Game | Honkai: Star Rail (global iOS) |
| Phone | Samsung Galaxy A54, Android Chrome |

You also need **macOS 14+, Python 3.8+, Android SDK Platform-Tools (ADB) and Xcode Command Line Tools** on the Mac, a USB connection, USB debugging authorized on the phone, and macOS Screen Recording permission for the capture helper or launching terminal. The game must already be installed in PlayCover.

Other Android devices and PlayCover versions have not been verified.

## Optional PlayCover fork

The standalone bridge works with standard PlayCover. The [experimental fork](https://github.com/hematenergi/PlayCover/tree/feat/android-and-storage) adds a game menu for Android and external Documents management. Back up your data before testing it.

## Linked game data

From v0.2.1, Setup checks linked Documents folders for every detected game. Start checks only the selected game. If a drive is disconnected, reconnect it at its original location and retry. No data is moved. To check one game, run `./Start.command --check --game BUNDLE_ID`.

## Quick start

1. Install your game in PlayCover with PlayTools enabled. Quit the game before the first launch.
2. [Download the ZIP](https://github.com/hematenergi/playcover-touch-bridge/releases/download/v0.2.1/PlayCover-Touch-Bridge-v0.2.1.zip) and unzip it, or run `git clone https://github.com/hematenergi/playcover-touch-bridge.git`.
3. Connect one unlocked Android phone by USB. Enable USB debugging, approve the Mac, and make sure Chrome is enabled.
4. Double-click **Setup.command** once. It checks the tools and phone without opening a game. If Homebrew is available, it asks before installing missing Python or ADB. Otherwise it prints manual download links. For missing Apple tools, run `xcode-select --install` and retry after installation.
5. Double-click **Start.command**. Pick a game by number if prompted. Keep Terminal open. When Chrome opens on the phone, tap **Fullscreen** and rotate to landscape.

If Finder cannot launch the scripts, open Terminal in the extracted folder and run `sh Setup.command`, then `sh Start.command`. The first launch builds the helpers. Allow Screen Recording on the Mac if prompted.

### Choose a game

One runnable game launches directly. With several, press Enter for global HSR if installed, or type the number of your choice. To switch, stop the host and quit the previous game first. For scripts, use an explicit ID.

```sh
./Start.command --list-games
./Start.command --check
./Start.command --game com.HoYoverse.hkrpgoversea
```

`PLAYTOUCH_APP` also accepts the listed ID. The launcher reads each local bundle’s executable from its Info.plist. There is no need to edit Python. See [troubleshooting](SKILL.md#troubleshooting) if a game fails to attach.

**Reconnect** — If the USB cable disconnects, stop the host with Ctrl+C, reconnect and run Start.command again with the same game. You can leave the game open if the bridge originally launched it.

**Stop:** press **Ctrl+C** in the bridge Terminal. To play normally again, quit the game and reopen it through PlayCover. **Release touches** on the phone releases all held contacts.

## Stream and touch controls

### Video

Tap **Stream** on the phone to change settings without restarting the game.

| Preset | FPS | Width | JPEG quality |
| --- | --- | --- | --- |
| Responsive | 60 | 640 px | 35% |
| Balanced (default) | 60 | 960 px | 45% |
| Sharp | 30 | 1280 px | 70% |

Custom settings support 30/45/60 FPS, widths of 640/960/1280/1600 px, and JPEG quality of 20–90%. Tap **Apply** to save them for the next launch. These settings affect the video feed, not the game’s graphics settings. The FPS counter shows frames drawn by the phone browser, not the selected target.

### Toolbar

Drag the **⠿** handle to move the toolbar. **↔ / ↕** switches its orientation; the default is vertical at the left edge. The handle also supports arrow keys, and the toolbar stays inside the viewport after rotation or fullscreen changes.

Under **Stream → Toolbar**, choose the layout, normal opacity, faded opacity, and two-second auto-fade. Touch the toolbar to wake it; reset its position to return it to the left edge. These preferences save immediately in the phone’s local storage, separately from video settings.

### Performance overlay

Enable **Stream → Show performance overlay** on the phone. Drag the panel to move it. Tap to expand or collapse. It shrinks to a single line after five seconds. The preference and position stay on this phone.

The compact line shows decoded FPS and JPEG payload Mbps over the last sample interval. Details include received FPS, target FPS, decoded dimensions, viewport dimensions in CSS pixels and device pixel ratio. Status and touch RTT measure browser request through host and native reply, including processing. The panel reports median and touch p95 over up to 60 recent replies. A dash means no samples. RTT excludes the time until a changed frame appears.

### Mac touch markers

Enable **Touch markers on Mac** in **Stream** to see numbered contacts over the foreground game window. The transparent overlay follows the window and ignores mouse input. Markers hide when fingers lift, input expires, or another Mac app takes focus.

## How it works

The bridge captures the Mac game window and sends JPEG frames to Android Chrome. The phone sends independent touch contacts back to PlayTools’ touch API, allowing simultaneous UIKit touches rather than a fixed keyboard or pointer mapping.

The launcher injects a temporary module using `DYLD_INSERT_LIBRARIES`. It does not patch the installed game binary, PlayTools framework, or existing keymaps.

The host listens on Mac loopback ports **19470** and **19471**. ADB reverse provides USB access, and requests require a random session token. Closing the phone page or losing its heartbeat releases held touches, with a fallback timeout of about **3–4 seconds**.

## Limits and measured results

- **Game compatibility.** Discovery confirms a runnable bundle only. Check video, input and two simultaneous touches per title.
- **JPEG video, no audio forwarding.** Stream targets go up to 60 FPS. Actual performance depends on the game, Mac, and phone.
- **Restart after changing the game window’s orientation or aspect ratio.** Cropping uses its current aspect ratio and the Mac window’s title bar height.
- **Verified in use:** independent touch IDs, simultaneous UIKit touches, live video and working control on Galaxy A54, live resolution/quality changes, and numbered Mac touch markers. Not every mini game has been tested.
- **Observed video rate:** around 48–54 decoded FPS on the connected Galaxy A54 with a 60 FPS target, while switching between 640 px / 35% and 960 px / 45%. End-to-end latency and long-session stability have not been instrumented.

<details>
<summary>Video renderer notes</summary>

The browser requests the latest available frame after decoding the previous one, skipping older frames instead of accumulating an MJPEG playback queue. Frames use a native image element; the earlier desynchronized canvas could retain an old visible surface while its pixels and FPS counter updated.

Visual synchronization was checked against a contemporaneous server frame during the mini game. A retained browser frame cursor also recovers when the host’s frame counter resets.

</details>

## Development and removal

`TouchBridge.m` receives touches inside the game. `Capture.swift` captures window frames. `host.py` serves the browser UI in `index.html`.

**Do not share `build/session.json`: it contains the local session token.** Game output and capture diagnostics stay under `build/`.

<details>
<summary>Transport and toolbar checks</summary>

Run `python3 -m unittest test_launcher` for offline checks. The optional `node gesture_check.cjs` requires Playwright and Chrome and simulates two contacts against a mocked game. These development tools are unnecessary for gameplay.

Run `python3 self_check.py` while the bridge is active for transport and authentication checks. It does not send game touches.

For the toolbar check, unlock the phone and show the bridge in Android Chrome, then run:

```sh
adb -d forward tcp:19472 localabstract:chrome_devtools_remote
node ui_check.mjs
adb -d forward --remove tcp:19472
```

The toolbar check requires Node 22+. It exercises touch dragging, input isolation, orientation, fade, opacity, viewport bounds, and persistence, then restores the original toolbar preferences. Remove the debug forwarding when finished, including if the check fails.

</details>

To remove the bridge, stop it, quit the game, then delete the project folder and `~/Library/Containers/io.playcover.PlayCover/TouchBridge/`. Nothing auto-starts.

## Credits and feedback

Game discovery, directory creation and overlay designs were adapted from [chanLik1208-dev’s PlayTouch fork](https://github.com/chanLik1208-dev/playcover-touch-bridge/tree/85c15ef0c538937fd0073dcb4131a7b35c687e96). The statistics functions follow its median and p95 calculations. This version retains the Android USB transport.

Built by [Dany Arkham / hematenergi](https://github.com/hematenergi), also the author of [Fragment](https://github.com/hematenergi/fragment). Licensed under [MIT](LICENSE).

Built for [PlayCover](https://github.com/PlayCover/PlayCover), using [PlayTools](https://github.com/PlayCover/PlayTools) for touch input. This project is not an official PlayCover release.

[Report an issue](https://github.com/hematenergi/playcover-touch-bridge/issues) with your Mac and macOS version, PlayCover version, game, Android model, and what happened. Reports from other games are welcome; start with [SKILL.md](SKILL.md) when adapting the bridge.
