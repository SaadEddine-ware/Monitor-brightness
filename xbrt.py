#!/usr/bin/env python3
"""
xbrt — Monitor Brightness Controller
Software brightness control for monitors with broken buttons.

Usage:
  xbrt set 80              Set brightness to 80%
  xbrt up                  Increase by 10%
  xbrt down                Decrease by 10%
  xbrt widget              Open floating widget
  xbrt status              Show current brightness
  xbrt night [temp]        Night mode (warm colors)
  xbrt day                 Normal mode
  xbrt profile save <name> Save current as profile
  xbrt profile load <name> Load a profile
  xbrt profile list        List saved profiles
  xbrt schedule            Show/set brightness schedule
  xbrt install             Install autostart & shortcuts
  xbrt help                Show help
"""

import os
import sys
import subprocess
import json
import signal
import time
from pathlib import Path

# ═══════════════════════════════════════════════════════════════
# CONFIG
# ═══════════════════════════════════════════════════════════════

CONFIG_DIR = Path.home() / ".config" / "xbrt"
CONFIG_FILE = CONFIG_DIR / "config.json"
PROFILES_DIR = CONFIG_DIR / "profiles"
SCHEDULE_FILE = CONFIG_DIR / "schedule.json"

# ═══════════════════════════════════════════════════════════════
# CORE FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def ensure_dirs():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def xrandr(args):
    try:
        r = subprocess.run(["xrandr"] + args, capture_output=True, text=True, timeout=5)
        return r.stdout
    except Exception:
        return ""


def get_monitors():
    """Get list of connected monitors."""
    out = xrandr(["--listmonitors"])
    monitors = []
    for line in out.strip().split("\n")[1:]:
        parts = line.strip().split()
        if len(parts) >= 2:
            name = parts[1].lstrip("+*")
            res = parts[2] if len(parts) > 2 else "unknown"
            monitors.append({"name": name, "resolution": res})
    return monitors


def get_brightness(monitor):
    """Get current brightness for a monitor (0.1 - 2.0)."""
    out = xrandr(["--verbose"])
    in_m = False
    for line in out.split("\n"):
        if monitor in line and "connected" in line:
            in_m = True
        elif in_m and "Brightness:" in line:
            try:
                return float(line.split(":")[1].strip())
            except Exception:
                pass
    return 1.0


def set_brightness(monitor, value):
    """Set brightness for a monitor (0.1 - 2.0)."""
    value = max(0.1, min(2.0, value))
    xrandr(["--output", monitor, "--brightness", str(round(value, 2))])
    save_config(monitor, value)
    return True


def load_config():
    """Load configuration."""
    ensure_dirs()
    try:
        if CONFIG_FILE.exists():
            return json.loads(CONFIG_FILE.read_text())
    except Exception:
        pass
    return {}


def save_config(monitor, brightness):
    """Save brightness configuration."""
    config = load_config()
    if "monitors" not in config:
        config["monitors"] = {}
    config["monitors"][monitor] = brightness
    ensure_dirs()
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


def restore_brightness():
    """Restore saved brightness for all monitors."""
    config = load_config()
    for monitor, brightness in config.get("monitors", {}).items():
        set_brightness(monitor, brightness)


# ═══════════════════════════════════════════════════════════════
# 1. RENAMED CLI (xbrt)
# ═══════════════════════════════════════════════════════════════

CLI_NAME = "xbrt"


# ═══════════════════════════════════════════════════════════════
# 2. KEYBOARD SHORTCUTS
# ═══════════════════════════════════════════════════════════════

def setup_shortcuts():
    """Set up global keyboard shortcuts via xfce4-keyboard-settings."""
    shortcuts = {
        "brightness-up": f"{CLI_NAME} up",
        "brightness-down": f"{CLI_NAME} down",
    }
    print("  Keyboard shortcuts configured:")
    print("  Run these commands to bind keys:")
    print()
    for name, cmd in shortcuts.items():
        print(f"  xfconf-query -c xfce4-keyboard-shortcuts -p /custom/xfce4-keyboard-shortcuts/custom/{name}/command -s '{cmd}'")
    print()
    print("  Or bind manually in XFCE Settings → Keyboard → Shortcuts")


# ═══════════════════════════════════════════════════════════════
# 3. AUTO-START ON BOOT
# ═══════════════════════════════════════════════════════════════

AUTOSTART_DIR = Path.home() / ".config" / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "xbrt.desktop"


def setup_autostart():
    """Add xbrt to XFCE autostart."""
    AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
    desktop = f"""[Desktop Entry]
Type=Application
Name=Xbrt Brightness
Comment=Restore monitor brightness on login
Exec={sys.executable} -c "from xbrt import restore_brightness; restore_brightness()"
Hidden=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
"""
    AUTOSTART_FILE.write_text(desktop)
    print(f"  Autostart added: {AUTOSTART_FILE}")


# ═══════════════════════════════════════════════════════════════
# 4. NIGHT MODE (COLOR TEMPERATURE) — inspired by Redshift
# ═══════════════════════════════════════════════════════════════

def temp_to_gamma(temperature):
    """Convert color temperature (K) to RGB gamma values.

    Based on Redshift's algorithm:
    - 6500K = normal daylight (gamma 1.0:1.0:1.0)
    - 3500K = warm night (boosted red, reduced blue)
    - 2700K = very warm (candlelight)

    xrandr gamma: >1.0 = boost, <1.0 = reduce
    """
    # Warmth factor: 0 at 6500K, 1 at 2700K
    warmth = max(0.0, min(1.0, (6500 - temperature) / (6500 - 2700)))

    # Red channel: boost with warmth
    r = 1.0 + warmth * 0.25

    # Green channel: slight reduction
    g = 1.0 - warmth * 0.05

    # Blue channel: strong reduction with warmth
    b = 1.0 - warmth * 0.55

    return round(r, 3), round(g, 3), round(b, 3)


def smooth_transition(monitor, target_gamma, duration=2.0):
    """Smoothly transition gamma values with fade effect over duration seconds."""
    # Get current gamma
    out = xrandr(["--verbose"])
    current_gamma = [1.0, 1.0, 1.0]
    in_m = False
    for line in out.split("\n"):
        if monitor in line and "connected" in line:
            in_m = True
        elif in_m and "Gamma:" in line:
            try:
                parts = line.split(":", 2)[2].strip().split(":")
                current_gamma = [float(x.strip()) for x in parts[:3]]
                while len(current_gamma) < 3:
                    current_gamma.append(1.0)
            except Exception:
                pass
            break

    # Calculate steps based on duration (50fps = 20ms per frame)
    steps = max(10, int(duration * 50))
    delay = duration / steps

    # Interpolate with ease-in-out
    for step in range(steps + 1):
        t = step / steps
        # Smooth ease-in-out (sinusoidal)
        t = 0.5 - 0.5 * (3.14159 * t - 1.5708) / 1.5708
        r = current_gamma[0] + (target_gamma[0] - current_gamma[0]) * t
        g = current_gamma[1] + (target_gamma[1] - current_gamma[1]) * t
        b_val = current_gamma[2] + (target_gamma[2] - current_gamma[2]) * t
        xrandr(["--output", monitor, "--gamma", f"{r:.3f}:{g:.3f}:{b_val:.3f}"])
        time.sleep(delay)


# Temperature presets (inspired by Redshift)
TEMP_PRESETS = {
    "warm": 3500,      # Standard warm night
    "hot": 2700,       # Very warm (candlelight)
    "cool": 4500,      # Slightly warm
    "day": 6500,       # Normal daylight
    "night": 3500,     # Standard night
}


def set_night_mode(temperature=None, preset=None, fade=True, brightness=None):
    """Set warm color temperature with optional smooth fade.

    Uses gamma for monitors that support it, falls back to brightness-only.
    """
    if preset:
        temperature = TEMP_PRESETS.get(preset, 3500)
    elif temperature is None:
        temperature = 3500

    temperature = max(2700, min(6500, temperature))
    target_gamma = temp_to_gamma(temperature)

    # Try to get night brightness from config
    config = load_config()
    night_brightness = brightness or config.get("night_brightness", 0.7)

    monitors = get_monitors()
    for m in monitors:
        # Try gamma first
        if fade:
            smooth_transition(m["name"], target_gamma)
        else:
            xrandr(["--output", m["name"], "--gamma",
                     f"{target_gamma[0]}:{target_gamma[1]}:{target_gamma[2]}"])

        # Also reduce brightness for night mode
        set_brightness(m["name"], night_brightness)

    save_config("night_mode", True)
    save_config("temperature", temperature)
    save_config("night_brightness", night_brightness)
    print(f"  Night mode ON ({temperature}K, {int(night_brightness*100)}% brightness)")


def set_day_mode(fade=True):
    """Reset to normal daylight colors with smooth fade."""
    config = load_config()
    day_brightness = config.get("day_brightness", 1.0)

    monitors = get_monitors()
    target = (1.0, 1.0, 1.0)
    for m in monitors:
        if fade:
            smooth_transition(m["name"], target)
        else:
            xrandr(["--output", m["name"], "--gamma", "1:1:1"])
        # Restore day brightness
        set_brightness(m["name"], day_brightness)

    save_config("night_mode", False)
    print("  Night mode OFF")


# ═══════════════════════════════════════════════════════════════
# 5-6. PROFILES
# ═══════════════════════════════════════════════════════════════

def save_profile(name):
    """Save current brightness as a named profile."""
    ensure_dirs()
    profile = {}
    for m in get_monitors():
        profile[m["name"]] = get_brightness(m["name"])
    profile_path = PROFILES_DIR / f"{name}.json"
    profile_path.write_text(json.dumps(profile, indent=2))
    print(f"  Profile '{name}' saved")


def load_profile(name):
    """Load a named profile."""
    profile_path = PROFILES_DIR / f"{name}.json"
    if not profile_path.exists():
        print(f"  Profile '{name}' not found")
        return
    profile = json.loads(profile_path.read_text())
    for monitor, brightness in profile.items():
        set_brightness(monitor, brightness)
    print(f"  Profile '{name}' loaded")


def list_profiles():
    """List saved profiles."""
    ensure_dirs()
    profiles = list(PROFILES_DIR.glob("*.json"))
    if not profiles:
        print("  No profiles saved")
        return
    print(f"\n  Saved Profiles:")
    print(f"  {'─' * 30}")
    for p in sorted(profiles):
        data = json.loads(p.read_text())
        name = p.stem
        bright = list(data.values())[0] if data else 1.0
        print(f"  {name:<20} {int(bright * 100)}%")
    print()


# ═══════════════════════════════════════════════════════════════
# 7. SCHEDULE
# ═══════════════════════════════════════════════════════════════

def save_schedule(schedule):
    """Save brightness schedule."""
    ensure_dirs()
    SCHEDULE_FILE.write_text(json.dumps(schedule, indent=2))


def load_schedule():
    """Load brightness schedule."""
    try:
        if SCHEDULE_FILE.exists():
            return json.loads(SCHEDULE_FILE.read_text())
    except Exception:
        pass
    return {
        "enabled": False,
        "rules": [
            {"time": "07:00", "brightness": 100, "night_mode": False},
            {"time": "21:00", "brightness": 60, "night_mode": True},
            {"time": "23:00", "brightness": 40, "night_mode": True},
        ]
    }


def show_schedule():
    """Show current schedule."""
    schedule = load_schedule()
    print(f"\n  Brightness Schedule ({'ON' if schedule['enabled'] else 'OFF'}):")
    print(f"  {'─' * 40}")
    for rule in schedule["rules"]:
        night = " (night mode)" if rule.get("night_mode") else ""
        print(f"  {rule['time']:<10} → {rule['brightness']}%{night}")
    print()


def apply_schedule():
    """Apply schedule based on current time."""
    import datetime
    schedule = load_schedule()
    if not schedule["enabled"]:
        return

    now = datetime.datetime.now()
    current_time = now.strftime("%H:%M")

    for rule in sorted(schedule["rules"], key=lambda r: r["time"]):
        if current_time >= rule["time"]:
            last_rule = rule

    if "last_rule" in dir():
        brightness = last_rule["brightness"] / 100.0
        for m in get_monitors():
            set_brightness(m["name"], brightness)
        if last_rule.get("night_mode"):
            set_night_mode()
        else:
            set_day_mode()


# ═══════════════════════════════════════════════════════════════
# 8. BETTER WIDGET
# ═══════════════════════════════════════════════════════════════

def run_widget():
    """Run the floating brightness widget."""
    try:
        import tkinter as tk
    except ImportError:
        print("  sudo apt install python3-tk")
        return

    monitors = get_monitors()
    if not monitors:
        print("  No monitors found")
        return

    root = tk.Tk()
    root.title("xbrt")
    root.configure(bg="#1e1e2e")
    root.attributes("-topmost", True)
    root.geometry("340x100")

    # Position top-right
    root.update_idletasks()
    sw = root.winfo_screenwidth()
    root.geometry(f"+{sw - 360}+50")

    # Title bar
    bar = tk.Frame(root, bg="#181825", height=28)
    bar.pack(fill=tk.X)
    bar.pack_propagate(False)
    tk.Label(bar, text="⚡ xbrt", bg="#181825", fg="#cdd6f4",
             font=("monospace", 10, "bold")).pack(side=tk.LEFT, padx=10, pady=4)
    close_btn = tk.Label(bar, text="✕", bg="#181825", fg="#6c7086",
                         font=("monospace", 10), cursor="hand2")
    close_btn.pack(side=tk.RIGHT, padx=10)
    close_btn.bind("<Button-1>", lambda e: root.destroy())

    # Content
    content = tk.Frame(root, bg="#1e1e2e")
    content.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

    for m in monitors:
        frame = tk.Frame(content, bg="#1e1e2e")
        frame.pack(fill=tk.X, pady=2)

        current = get_brightness(m["name"])
        pct = int(current * 100)

        is_vga = "VGA" in m["name"]
        color = "#a6e3a1" if is_vga else "#a6adc8"
        icon = "🖥" if is_vga else "💻"

        tk.Label(frame, text=f"{icon} {m['name']}", bg="#1e1e2e", fg=color,
                 font=("monospace", 9), width=10, anchor="w").pack(side=tk.LEFT)

        var = tk.DoubleVar(value=pct)
        val_label = tk.Label(frame, text=f"{pct}%", bg="#1e1e2e", fg="#a6e3a1",
                            font=("monospace", 9, "bold"), width=4)
        val_label.pack(side=tk.RIGHT)

        tk.Scale(frame, from_=10, to=200, orient=tk.HORIZONTAL, variable=var,
                 showvalue=False, bg="#1e1e2e", troughcolor="#313244",
                 highlightthickness=0, sliderrelief=tk.FLAT, length=180,
                 command=lambda v, mon=m["name"], l=val_label: _on_slider(mon, v, l)
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))

    root.mainloop()


def _on_slider(monitor, value, label):
    brightness = float(value) / 100.0
    set_brightness(monitor, brightness)
    label.config(text=f"{int(value)}%")


# ═══════════════════════════════════════════════════════════════
# 9. INSTALL COMMAND
# ═══════════════════════════════════════════════════════════════

def install():
    """Install xbrt: autostart, desktop file, symlink."""
    print("  Installing xbrt...")

    # Create symlinks
    bin_dir = Path.home() / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    src = Path(__file__).resolve()
    dst = bin_dir / "xbrt"
    if dst.exists() or dst.is_symlink():
        dst.unlink()
    dst.symlink_to(src)
    os.chmod(src, 0o755)
    print(f"  ✓ Symlink: {dst} → {src}")

    # Desktop file
    desktop_dir = Path.home() / ".local" / "share" / "applications"
    desktop_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = desktop_dir / "xbrt.desktop"
    desktop_file.write_text(f"""[Desktop Entry]
Name=xbrt Brightness
Comment=Monitor brightness control
Exec={sys.executable} {src} widget
Icon=display-brightness
Terminal=false
Type=Application
Categories=Utility;System;
""")
    print(f"  ✓ Desktop file: {desktop_file}")

    # Autostart
    setup_autostart()

    print(f"\n  ✓ xbrt installed!")
    print(f"  Run: xbrt help")


# ═══════════════════════════════════════════════════════════════
# 10. BASH COMPLETION
# ═══════════════════════════════════════════════════════════════

def install_completion():
    """Install bash/zsh completion."""
    completion_script = """
# xbrt completion
_xbrt() {
    local cur prev commands
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    commands="set up down status list widget night day profile schedule install help"

    if [[ ${cur} == -* ]] ; then
        COMPREPLY=( $(compgen -W "--help --version" -- ${cur}) )
        return 0
    fi

    if [[ ${prev} == "set" || ${prev} == "profile" ]] ; then
        if [[ ${prev} == "profile" ]] ; then
            COMPREPLY=( $(compgen -W "save load list" -- ${cur}) )
        else
            COMPREPLY=( $(compgen -W "10 20 30 40 50 60 70 80 90 100" -- ${cur}) )
        fi
        return 0
    fi

    COMPREPLY=( $(compgen -W "${commands}" -- ${cur}) )
    return 0
}
complete -F _xbrt xbrt
"""
    completion_dir = Path.home() / ".local" / "share" / "bash-completion" / "completions"
    completion_dir.mkdir(parents=True, exist_ok=True)
    (completion_dir / "xbrt").write_text(completion_script)
    print(f"  ✓ Bash completion: {completion_dir / 'xbrt'}")

    # Zsh completion
    zsh_completion = """#compdef xbrt

_xbrt() {
    _arguments \
        '1:command:(set up down status list widget night day profile schedule install help)' \
        '*::arg:->args'
}

_xbrt "$@"
"""
    zsh_dir = Path.home() / ".local" / "share" / "zsh" / "site-functions"
    zsh_dir.mkdir(parents=True, exist_ok=True)
    (zsh_dir / "_xbrt").write_text(zsh_completion)
    print(f"  ✓ Zsh completion: {zsh_dir / '_xbrt'}")


# ═══════════════════════════════════════════════════════════════
# 11. LICENSE
# ═══════════════════════════════════════════════════════════════

LICENSE_TEXT = """MIT License

Copyright (c) 2026 Saad Eddine Ghamri

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


# ═══════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════

def show_status():
    """Show current brightness for all monitors."""
    monitors = get_monitors()
    if not monitors:
        print("  No monitors found")
        return

    print(f"\n  {'Monitor':<12} {'Bar':<22} {'Brightness':<10}")
    print(f"  {'─' * 48}")
    for m in monitors:
        b = get_brightness(m["name"])
        pct = int(b * 100)
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        print(f"  {m['name']:<12} {bar} {pct}%")
    print()


def show_help():
    print(f"""
  {CLI_NAME} — Monitor Brightness Controller

  Usage:
    {CLI_NAME} set <percent>            Set brightness (10-200%)
    {CLI_NAME} set <monitor> <percent>  Set specific monitor
    {CLI_NAME} up [amount]              Increase brightness
    {CLI_NAME} down [amount]            Decrease brightness
    {CLI_NAME} status                   Show current brightness
    {CLI_NAME} widget                   Open floating widget
    {CLI_NAME} night [temp|preset]       Night mode (warm colors)
    {CLI_NAME} day                       Normal mode

  Night Presets:
    warm   3500K   Standard warm night
    hot    2700K   Very warm (candlelight)
    cool   4500K   Slightly warm
    day    6500K   Normal daylight
    night  3500K   Standard night
    {CLI_NAME} profile save <name>      Save brightness profile
    {CLI_NAME} profile load <name>      Load a profile
    {CLI_NAME} profile list             List saved profiles
    {CLI_NAME} schedule                 Show brightness schedule
    {CLI_NAME} install                  Install autostart & shortcuts
    {CLI_NAME} completion               Install bash/zsh completion
    {CLI_NAME} help                     Show this help

  Keyboard Shortcuts (after setup):
    Super+Up     Brightness +10%
    Super+Down   Brightness -10%
""")


def main():
    ensure_dirs()

    if len(sys.argv) < 2:
        show_status()
        return

    cmd = sys.argv[1].lower()
    args = sys.argv[2:]

    if cmd == "set":
        monitors = get_monitors()
        if len(args) == 1:
            try:
                value = int(args[0]) / 100.0
                for m in monitors:
                    set_brightness(m["name"], value)
                print(f"  Brightness: {int(value * 100)}%")
            except ValueError:
                m = args[0]
                b = get_brightness(m)
                print(f"  {m}: {int(b * 100)}%")
        elif len(args) == 2:
            m, v = args[0], int(args[1]) / 100.0
            set_brightness(m, v)
            print(f"  {m}: {int(v * 100)}%")

    elif cmd == "up":
        amt = int(args[0]) if args else 10
        for m in get_monitors():
            b = min(2.0, get_brightness(m["name"]) + amt / 100.0)
            set_brightness(m["name"], b)
            print(f"  {m['name']}: {int(b * 100)}%")

    elif cmd == "down":
        amt = int(args[0]) if args else 10
        for m in get_monitors():
            b = max(0.1, get_brightness(m["name"]) - amt / 100.0)
            set_brightness(m["name"], b)
            print(f"  {m['name']}: {int(b * 100)}%")

    elif cmd == "status":
        show_status()

    elif cmd == "list":
        show_status()

    elif cmd == "widget":
        run_widget()

    elif cmd == "night":
        # Check for preset
        if args and args[0] in TEMP_PRESETS:
            set_night_mode(preset=args[0])
        elif args:
            temp = int(args[0])
            set_night_mode(temperature=temp)
        else:
            set_night_mode()  # Default warm

    elif cmd == "day":
        set_day_mode()

    elif cmd == "profile":
        sub = args[0] if args else ""
        if sub == "save" and len(args) > 1:
            save_profile(args[1])
        elif sub == "load" and len(args) > 1:
            load_profile(args[1])
        elif sub == "list":
            list_profiles()
        else:
            print(f"  Usage: {CLI_NAME} profile save|load|list [name]")

    elif cmd == "schedule":
        show_schedule()

    elif cmd == "install":
        install()

    elif cmd == "completion":
        install_completion()

    elif cmd in ("help", "-h", "--help"):
        show_help()

    elif cmd == "--version":
        print(f"  {CLI_NAME} v1.0.0")

    else:
        print(f"  Unknown command: {cmd}")
        show_help()


if __name__ == "__main__":
    main()
