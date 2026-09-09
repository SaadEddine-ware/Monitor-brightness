# xbrt — Monitor Brightness Controller

Software brightness control for monitors with broken buttons.

- **Linux**: uses `xrandr --brightness` (original scripts)
- **Windows**: uses the Windows gamma ramp API via `xbrt_win.py` + `brightness_gui.py`

## Windows Install

```powershell
powershell -ExecutionPolicy Bypass -File install_windows.ps1
```

This copies the app to `%LOCALAPPDATA%\Programs\MonitorBrightness`, creates a
**Desktop / Start Menu shortcut** for the GUI, and adds the `xbrt` command to
your PATH so it works from any terminal.

Then:

```powershell
xbrt status          # list monitors + brightness
xbrt set 70          # set all monitors to 70%
xbrt up              # brightness +10%
xbrt down            # brightness -10%
xbrt night warm      # night mode (warm colors)
xbrt day             # back to normal
xbrt profile save gaming
```

Or just double-click **Monitor Brightness** and use the sliders.

## Install (Linux)

```bash
./install.sh
```

Or manually:
```bash
chmod +x xbrt.py
ln -sf "$(pwd)/xbrt.py" ~/.local/bin/xbrt
```

## Quick Start

```bash
xbrt set VGA-1 70       # Set VGA monitor to 70%
xbrt up                  # Increase brightness
xbrt down                # Decrease brightness
xbrt widget              # Open floating slider
```

## Features

- **CLI & GUI** — Use from terminal or floating widget
- **Night mode** — Warm color temperature for late nights
- **Profiles** — Save and load brightness presets
- **Schedule** — Auto-dim at night, brighten in morning
- **Autostart** — Remembers settings across reboots
- **Keyboard shortcuts** — Global hotkeys for quick control
- **Tab completion** — Bash and zsh completion

## Commands

| Command | Description |
|---------|-------------|
| `xbrt set <percent>` | Set brightness (10-200%) |
| `xbrt set <monitor> <percent>` | Set specific monitor |
| `xbrt up [amount]` | Increase brightness |
| `xbrt down [amount]` | Decrease brightness |
| `xbrt status` | Show current brightness |
| `xbrt widget` | Open floating slider |
| `xbrt night [temp]` | Night mode (default: 3500K) |
| `xbrt day` | Normal mode |
| `xbrt profile save <name>` | Save brightness profile |
| `xbrt profile load <name>` | Load a profile |
| `xbrt profile list` | List saved profiles |
| `xbrt schedule` | Show brightness schedule |
| `xbrt install` | Install autostart & shortcuts |
| `xbrt completion` | Install bash/zsh completion |

## How It Works

Uses `xrandr --brightness` which adjusts the gamma ramp — a software-based brightness control that works on any monitor, including VGA.

## License

MIT
