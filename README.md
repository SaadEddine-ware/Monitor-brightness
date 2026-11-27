<p align="center">
  <img src="./assets/Monitor-brightness-banner.svg" alt="xbrt: software brightness control for monitors on Linux and Windows" width="100%">
</p>

<p align="center">
  <strong>Software brightness control for monitors with broken buttons.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/license-MIT-28c840?style=for-the-badge&labelColor=0d1117"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python" src="https://img.shields.io/badge/python-3-00ffcc?style=for-the-badge&labelColor=0d1117"></a>
  <a href="#install"><img alt="Platforms Linux and Windows" src="https://img.shields.io/badge/platforms-Linux%20%7C%20Windows-febc2e?style=for-the-badge&labelColor=0d1117"></a>
  <a href="#usage"><img alt="CLI xbrt" src="https://img.shields.io/badge/cli-xbrt-ff2e88?style=for-the-badge&labelColor=0d1117"></a>
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> •
  <a href="#install">Install</a> •
  <a href="#usage">Usage</a> •
  <a href="#behavior-notes">Behavior notes</a> •
  <a href="#troubleshooting">Troubleshooting</a> •
  <a href="#development">Development</a> •
  <a href="#license">License</a>
</p>

---

**xbrt** is a small CLI and GUI for changing monitor brightness in software. Linux uses `xrandr --brightness`; Windows uses the gamma ramp API through `xbrt_win.py` and a tkinter GUI in `brightness_gui.py`. It is useful when a monitor's physical buttons are broken or unavailable.

> This adjusts the video gamma ramp. It does not change a monitor's hardware backlight, so results vary by display and driver.

<p align="center">
  <img src="./assets/Monitor-brightness-demo.svg" alt="Terminal demo of xbrt status, set, and night mode commands" width="900">
</p>

<details>
<summary><strong>Text transcript</strong></summary>

```text
$ xbrt status
HDMI-1  100%   |   DP-1  100%
$ xbrt set 70
HDMI-1  70%    |   DP-1  70%
$ xbrt night warm
gamma ramp: r 1.25  g 0.95  b 0.45
```

</details>

## What it does

- **Per-monitor control** — target one display or apply brightness to all attached monitors.
- **CLI and GUI** — `xbrt` from a terminal, plus a floating slider on Linux and an always-on-top window on Windows.
- **Night mode** — warm color temperature with a default of 3500K; `xbrt day` restores normal gamma.
- **Profiles and schedules** — save brightness presets and store time-based rules in JSON config files.
- **Restore on login** — the installer adds an autostart entry that reapplies saved brightness.
- **Shortcut guidance** — `xbrt install` prints XFCE commands for binding `xbrt up` and `xbrt down` to keys.
- **Windows integration** — `install_windows.ps1` copies the app, creates Desktop and Start Menu shortcuts, and adds `xbrt` to the user PATH.

## Why

There is no dependency on monitor firmware or vendor utilities. Both backends work by changing the gamma ramp, which means the same workflow applies to VGA, HDMI, DisplayPort, and virtual displays that expose a gamma ramp.

## Install

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File install_windows.ps1
```

The installer copies `xbrt_win.py`, `brightness_gui.py`, `brightness-gui.bat`, and `xbrt.cmd` to `%LOCALAPPDATA%\Programs\MonitorBrightness`, creates GUI shortcuts, and adds that folder to the user PATH. Open a new terminal after installation.

Launch the GUI from **Monitor Brightness** on the Desktop or Start Menu, or run:

```powershell
xbrt status
xbrt set 70
xbrt night warm
```

Config lives in `%APPDATA%\xbrt`.

### Linux

```bash
./install.sh
```

The script symlinks `xbrt.py` into `~/.local/bin/xbrt`, installs a desktop entry, and adds a login entry that restores saved brightness. Requires `xrandr` and, for the floating widget, `python3-tk`.

Manual alternative:

```bash
chmod +x xbrt.py
ln -sf "$(pwd)/xbrt.py" ~/.local/bin/xbrt
```

Config lives in `~/.config/xbrt`.

### Verify

```bash
xbrt help
xbrt status
xbrt list
```

## Usage

| Command | Description |
|---|---|
| `xbrt set <percent>` | Set brightness for all monitors, clamped to 10-200% |
| `xbrt set <monitor> <percent>` | Set one monitor |
| `xbrt up [amount]` | Increase brightness, default step 10 |
| `xbrt down [amount]` | Decrease brightness |
| `xbrt status` | Show current brightness |
| `xbrt list` | List attached displays |
| `xbrt widget` | Open the floating slider |
| `xbrt night [temp]` | Warm gamma; default 3500K, with presets such as `warm` on Windows |
| `xbrt day` | Restore normal gamma |
| `xbrt profile save <name>` | Save the current brightness as a named profile |
| `xbrt profile load <name>` | Load a profile |
| `xbrt profile list` | List saved profiles |
| `xbrt schedule` | Show stored schedule rules |
| `xbrt apply-schedule` | Apply the schedule now (Windows) |
| `xbrt restore` | Restore the last saved brightness (Windows) |
| `xbrt install` | Install autostart and shortcut guidance |
| `xbrt completion` | Install bash/zsh completion (Linux) |
| `xbrt help` | Show command help |

Examples:

```bash
xbrt set VGA-1 70
xbrt down 5
xbrt profile save gaming
xbrt profile load gaming
xbrt night 2700
xbrt day
```

## Behavior notes

- Brightness values are clamped to `0.1`-`2.0` on both backends.
- Linux writes monitor state to `~/.config/xbrt/config.json`; Windows writes to `%APPDATA%\xbrt\config.json`.
- Night mode is implemented as an RGB gamma transform inspired by Redshift, not as a color temperature service.
- Schedule rules are stored in `schedule.json`. Windows exposes `xbrt apply-schedule`; Linux defines an apply function but the CLI command only displays the schedule. Neither backend runs a background scheduler daemon.
- The Windows GUI reads and writes the same config directory as the CLI and includes night mode, profile controls, restore, refresh, and an always-on-top toggle.
- The Linux widget files (`brightness-widget.py`, `brightness-tray.py`) are separate tkinter scripts that use `xrandr` and their own config file.
- Keyboard shortcuts are not bound automatically; `xbrt install` prints the `xfconf-query` commands for XFCE and suggests binding the commands manually in other desktops.

## Troubleshooting

<details>
<summary><strong>xbrt is not recognized after the Windows install</strong></summary>

Open a new terminal so the updated user PATH is loaded. If it still fails, run the script from `%LOCALAPPDATA%\Programs\MonitorBrightness` or check that `xbrt.cmd` was copied.

</details>

<details>
<summary><strong>Linux reports no monitors or brightness does not change</strong></summary>

Verify `xrandr --listmonitors` works in the same shell. Brightness is applied through `xrandr --output OUTPUT --brightness VALUE`; some Wayland sessions and drivers ignore gamma changes.

</details>

<details>
<summary><strong>Widget will not start on Linux</strong></summary>

The widget imports tkinter and exits with an install hint if it is missing:

```bash
sudo apt install python3-tk
```

</details>

<details>
<summary><strong>Night mode looks wrong or does not reset</strong></summary>

Use `xbrt day` to restore normal gamma. Because the effect is gamma-based, other color management tools may overwrite it; reapply after changes.

</details>

## Development

Repository layout:

```text
xbrt.py              Linux CLI and core xrandr logic
xbrt_win.py          Windows CLI using SetDeviceGammaRamp
brightness_gui.py    Windows tkinter GUI
brightness-widget.py Linux floating slider
brightness-tray.py   Linux tray-style slider
install.sh           Linux symlink, desktop entry, autostart
install_windows.ps1  Windows copy, shortcuts, PATH
```

There is no packaging metadata or test suite in the repository. Run the scripts directly:

```bash
python xbrt.py help
python xbrt_win.py help   # Windows
```

## License

MIT. See [LICENSE](LICENSE).
