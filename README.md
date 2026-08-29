# xbrt — Monitor Brightness Controller

Software brightness control for monitors with broken buttons.

## Install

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
