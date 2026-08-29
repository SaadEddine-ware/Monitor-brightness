#!/usr/bin/env python3
"""
Monitor Brightness Controller
Software brightness control for monitors with broken buttons.

Usage:
  brightnessctl set 80        Set brightness to 80%
  brightnessctl up            Increase by 10%
  brightnessctl down          Decrease by 10%
  brightnessctl gui           Open GUI slider
  brightnessctl status        Show current brightness
  brightnessctl list          List available monitors
"""

import os
import sys
import subprocess
import json
from pathlib import Path

CONFIG_FILE = Path.home() / ".brightness_config.json"


def get_monitors():
    """Get list of connected monitors."""
    try:
        result = subprocess.run(
            ["xrandr", "--listmonitors"],
            capture_output=True, text=True, timeout=5
        )
        monitors = []
        for line in result.stdout.strip().split("\n")[1:]:  # Skip header
            # Format: "0: +*LVDS-1 1366/344x768/194+0+0  LVDS-1"
            parts = line.strip().split()
            if len(parts) >= 2:
                name = parts[1].lstrip("+*")
                res = parts[2] if len(parts) > 2 else "unknown"
                monitors.append({"name": name, "resolution": res})
        return monitors
    except Exception:
        return []


def get_brightness(monitor):
    """Get current brightness for a monitor (0.0 - 1.0)."""
    try:
        result = subprocess.run(
            ["xrandr", "--verbose"],
            capture_output=True, text=True, timeout=5
        )
        in_monitor = False
        for line in result.stdout.split("\n"):
            if monitor in line and "connected" in line:
                in_monitor = True
            elif in_monitor and "Brightness:" in line:
                return float(line.split(":")[1].strip())
        return 1.0
    except Exception:
        return 1.0


def set_brightness(monitor, value):
    """Set brightness for a monitor (0.0 - 1.0)."""
    value = max(0.1, min(2.0, value))  # Clamp between 10% and 200%
    try:
        subprocess.run(
            ["xrandr", "--output", monitor, "--brightness", str(value)],
            capture_output=True, timeout=5
        )
        save_config(monitor, value)
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False


def load_config():
    """Load saved configuration."""
    try:
        if CONFIG_FILE.exists():
            return json.loads(CONFIG_FILE.read_text())
    except Exception:
        pass
    return {}


def save_config(monitor, brightness):
    """Save brightness configuration."""
    config = load_config()
    config[monitor] = brightness
    try:
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
    except Exception:
        pass


def load_brightness(monitor):
    """Load saved brightness for a monitor."""
    config = load_config()
    return config.get(monitor, 1.0)


def restore_brightness():
    """Restore saved brightness for all monitors."""
    config = load_config()
    for monitor, brightness in config.items():
        set_brightness(monitor, brightness)


def list_monitors():
    """List all connected monitors with current brightness."""
    monitors = get_monitors()
    if not monitors:
        print("No monitors found.")
        return

    print(f"\n  Connected Monitors:")
    print(f"  {'─' * 40}")
    for m in monitors:
        brightness = get_brightness(m["name"])
        pct = int(brightness * 100)
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        print(f"  {m['name']:<12} {bar} {pct}%  ({m['resolution']})")
    print()


def set_brightness_cmd(args):
    """Handle set command."""
    monitors = get_monitors()
    if not monitors:
        print("No monitors found.")
        return

    if len(args) == 0:
        # Set all monitors
        value = 1.0
    elif len(args) == 1:
        # Could be brightness value or monitor name
        try:
            value = int(args[0]) / 100.0
            for m in monitors:
                set_brightness(m["name"], value)
            print(f"  Brightness set to {int(value * 100)}% for all monitors")
        except ValueError:
            # It's a monitor name
            monitor = args[0]
            brightness = get_brightness(monitor)
            print(f"  {monitor}: {int(brightness * 100)}%")
    elif len(args) == 2:
        monitor = args[0]
        value = int(args[1]) / 100.0
        if set_brightness(monitor, value):
            print(f"  {monitor}: {int(value * 100)}%")


def up_cmd(amount=10):
    """Increase brightness."""
    monitors = get_monitors()
    for m in monitors:
        current = get_brightness(m["name"])
        new_val = min(2.0, current + amount / 100.0)
        set_brightness(m["name"], new_val)
        print(f"  {m['name']}: {int(new_val * 100)}%")


def down_cmd(amount=10):
    """Decrease brightness."""
    monitors = get_monitors()
    for m in monitors:
        current = get_brightness(m["name"])
        new_val = max(0.1, current - amount / 100.0)
        set_brightness(m["name"], new_val)
        print(f"  {m['name']}: {int(new_val * 100)}%")


def gui_cmd():
    """Open GUI brightness controller."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        print("  tkinter not available. Install python3-tk:")
        print("  sudo apt install python3-tk")
        return

    monitors = get_monitors()
    if not monitors:
        print("No monitors found.")
        return

    root = tk.Tk()
    root.title("Brightness Controller")
    root.geometry("400x150")
    root.configure(bg="#1a1a2e")

    sliders = {}

    for i, m in enumerate(monitors):
        label = tk.Label(root, text=m["name"], bg="#1a1a2e", fg="#e0e0e0",
                        font=("Courier", 12, "bold"))
        label.grid(row=i, column=0, padx=20, pady=10, sticky="w")

        current = get_brightness(m["name"])
        slider = ttk.Scale(root, from_=10, to=200, value=current * 100,
                          command=lambda v, mon=m["name"]: on_slider_change(mon, float(v)))
        slider.grid(row=i, column=1, padx=10, pady=10, sticky="ew")

        pct_label = tk.Label(root, text=f"{int(current * 100)}%", bg="#1a1a2e", fg="#50fa7b",
                            font=("Courier", 12))
        pct_label.grid(row=i, column=2, padx=20, pady=10)

        sliders[m["name"]] = (slider, pct_label)

    root.columnconfigure(1, weight=1)

    def on_slider_change(monitor, value):
        brightness = value / 100.0
        set_brightness(monitor, brightness)
        if monitor in sliders:
            sliders[monitor][1].config(text=f"{int(value)}%")

    root.mainloop()


def show_help():
    """Show help text."""
    print("""
  Monitor Brightness Controller

  Usage:
    brightnessctl set <percent>     Set brightness (0-200%)
    brightnessctl set <monitor> <percent>
    brightnessctl up [amount]       Increase brightness (default: 10%)
    brightnessctl down [amount]     Decrease brightness (default: 10%)
    brightnessctl status            Show current brightness
    brightnessctl list              List all monitors
    brightnessctl gui               Open GUI slider
    brightnessctl restore           Restore saved brightness
    brightnessctl help              Show this help
""")


def main():
    if len(sys.argv) < 2:
        list_monitors()
        return

    cmd = sys.argv[1].lower()
    args = sys.argv[2:]

    if cmd == "set":
        set_brightness_cmd(args)
    elif cmd == "up":
        amount = int(args[0]) if args else 10
        up_cmd(amount)
    elif cmd == "down":
        amount = int(args[0]) if args else 10
        down_cmd(amount)
    elif cmd == "status":
        list_monitors()
    elif cmd == "list":
        list_monitors()
    elif cmd == "gui":
        gui_cmd()
    elif cmd == "restore":
        restore_brightness()
        print("  Brightness restored from saved config.")
    elif cmd in ("help", "-h", "--help"):
        show_help()
    else:
        print(f"  Unknown command: {cmd}")
        show_help()


if __name__ == "__main__":
    main()
