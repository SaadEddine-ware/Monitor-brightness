"""
xbrt-win — Monitor Brightness Controller for Windows.

Windows port of the Linux `xrandr`-based app. Brightness is applied
with the Windows gamma ramp API (SetDeviceGammaRamp), which is the
direct equivalent of `xrandr --brightness` and works on any monitor.

Usage:
  xbrt set 80                    Set brightness to 80%
  xbrt set <monitor> <percent>   Set one specific monitor
  xbrt up [amount]               Increase brightness by 10% (default)
  xbrt down [amount]             Decrease brightness by 10% (default)
  xbrt status                    Show current brightness
  xbrt list                      List monitors
  xbrt widget                    Open the GUI
  xbrt night [temp|preset]       Night mode with warm colors
  xbrt day                       Normal mode
  xbrt profile save <name>       Save current brightness as a profile
  xbrt profile load <name>       Load a saved profile
  xbrt profile list              List saved profiles
  xbrt schedule                  Show the brightness schedule
  xbrt apply-schedule            Apply schedule for current time
  xbrt restore                   Restore the last saved brightness
  xbrt help                      Show this help
"""

import ctypes
import datetime
import json
import os
import sys
import time
from ctypes import wintypes
from pathlib import Path

APP_NAME = "xbrt"

CONFIG_DIR = Path(os.environ.get("APPDATA", "~")) / APP_NAME
CONFIG_FILE = CONFIG_DIR / "config.json"
PROFILES_DIR = CONFIG_DIR / "profiles"
SCHEDULE_FILE = CONFIG_DIR / "schedule.json"

FULL_RAMP = 65280.0

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _user32():
    return ctypes.windll.user32


def _gdi32():
    return ctypes.windll.gdi32


class DISPLAY_DEVICE(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("DeviceName", wintypes.WCHAR * 32),
        ("DeviceString", wintypes.WCHAR * 128),
        ("StateFlags", wintypes.DWORD),
        ("DeviceID", wintypes.WCHAR * 128),
        ("DeviceKey", wintypes.WCHAR * 128),
    ]


class GAMMA_RAMP(ctypes.Structure):
    _fields_ = [
        ("Red", wintypes.WORD * 256),
        ("Green", wintypes.WORD * 256),
        ("Blue", wintypes.WORD * 256),
    ]


def ensure_dirs():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def get_monitors():
    """List attached displays as [{name, label}]."""
    user32 = _user32()
    monitors = []
    i = 0
    while True:
        dev = DISPLAY_DEVICE()
        dev.cb = ctypes.sizeof(dev)
        if not user32.EnumDisplayDevicesW(None, i, ctypes.byref(dev), 0):
            break
        if dev.StateFlags & 0x1:
            label = dev.DeviceString
            mon = DISPLAY_DEVICE()
            mon.cb = ctypes.sizeof(mon)
            if user32.EnumDisplayDevicesW(dev.DeviceName, 0, ctypes.byref(mon), 0):
                label = mon.DeviceString
            monitors.append({"name": dev.DeviceName, "label": label})
        i += 1
    return monitors


def _open_dc(monitor):
    gdi32 = _gdi32()
    return gdi32.CreateDCW(monitor, monitor, None, None)


def build_ramp(value, gamma=(1.0, 1.0, 1.0)):
    ramp = GAMMA_RAMP()
    value = max(0.1, min(2.0, value))
    for i in range(256):
        base = i * 256
        red = int(round(base * gamma[0] * value))
        green = int(round(base * gamma[1] * value))
        blue = int(round(base * gamma[2] * value))
        ramp.Red[i] = max(0, min(65535, red))
        ramp.Green[i] = max(0, min(65535, green))
        ramp.Blue[i] = max(0, min(65535, blue))
    return ramp


def read_ramp(monitor):
    """Read the current gamma ramp for a monitor, or None on failure."""
    dc = _open_dc(monitor)
    if not dc:
        return None
    try:
        ramp = GAMMA_RAMP()
        if not _gdi32().GetDeviceGammaRamp(dc, ctypes.byref(ramp)):
            return None
        return ramp
    finally:
        _gdi32().DeleteDC(dc)


def get_brightness(monitor):
    """Current brightness (0.1 - 2.0) read from the gamma ramp."""
    ramp = read_ramp(monitor)
    if ramp is None:
        return 1.0
    peak = max(ramp.Red[255], ramp.Green[255], ramp.Blue[255])
    return max(0.1, min(2.0, peak / FULL_RAMP))


def get_gamma(monitor):
    """Approximate per-channel gamma factors from the current ramp."""
    ramp = read_ramp(monitor)
    if ramp is None:
        return (1.0, 1.0, 1.0)
    return (
        max(0.1, ramp.Red[255] / FULL_RAMP),
        max(0.1, ramp.Green[255] / FULL_RAMP),
        max(0.1, ramp.Blue[255] / FULL_RAMP),
    )


def set_brightness(monitor, value, gamma=None):
    """Apply brightness to one monitor via the gamma ramp."""
    gamma = gamma or (1.0, 1.0, 1.0)
    value = max(0.1, min(2.0, value))
    dc = _open_dc(monitor)
    if not dc:
        return False
    try:
        ramp = build_ramp(value, gamma)
        _gdi32().SetDeviceGammaRamp(dc, ctypes.byref(ramp))
        save_config({"monitors": {monitor: value}})
        return True
    finally:
        _gdi32().DeleteDC(dc)


def apply_brightness(value, monitors=None, gamma=None):
    monitors = monitors or get_monitors()
    value = max(0.1, min(2.0, value))
    for m in monitors:
        set_brightness(m["name"], value, gamma)
    return monitors


def load_config():
    ensure_dirs()
    try:
        if CONFIG_FILE.exists():
            return json.loads(CONFIG_FILE.read_text())
    except Exception:
        pass
    return {}


def save_config(merge):
    config = load_config()
    config["monitors"] = {**config.get("monitors", {}), **merge.get("monitors", {})}
    for key, value in merge.items():
        if key != "monitors":
            config[key] = value
    ensure_dirs()
    try:
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
    except Exception:
        pass


def restore_brightness():
    config = load_config()
    for monitor, value in config.get("monitors", {}).items():
        set_brightness(monitor, value)
    if config.get("night_mode"):
        set_night_mode(temperature=config.get("temperature", 3500), fade=False)


def temp_to_gamma(temperature):
    warmth = max(0.0, min(1.0, (6500 - temperature) / (6500 - 2700)))
    red = 1.0 + warmth * 0.25
    green = 1.0 - warmth * 0.05
    blue = 1.0 - warmth * 0.55
    return round(red, 3), round(green, 3), round(blue, 3)


TEMP_PRESETS = {
    "warm": 3500,
    "hot": 2700,
    "cool": 4500,
    "day": 6500,
    "night": 3500,
}


def set_night_mode(temperature=None, preset=None, fade=True, brightness=None):
    if preset:
        temperature = TEMP_PRESETS.get(preset, 3500)
    elif temperature is None:
        temperature = 3500
    temperature = max(2700, min(6500, temperature))
    gamma = temp_to_gamma(temperature)

    config = load_config()
    night_brightness = brightness or config.get("night_brightness", 0.7)

    monitors = get_monitors()
    for m in monitors:
        if fade:
            smooth_transition(m["name"], gamma, night_brightness)
        else:
            set_brightness(m["name"], night_brightness, gamma)

    save_config({
        "night_mode": True,
        "temperature": temperature,
        "night_brightness": night_brightness,
    })
    return f"Night mode ON ({temperature}K, {int(night_brightness * 100)}% brightness)"


def set_day_mode(fade=True):
    config = load_config()
    day_brightness = config.get("day_brightness", 1.0)

    # gamma ramp = pure brightness, color restored automatically when ramp rebuilt
    monitors = get_monitors()
    for m in monitors:
        if fade:
            smooth_transition(m["name"], (1.0, 1.0, 1.0), day_brightness)
        else:
            set_brightness(m["name"], day_brightness)

    save_config({"night_mode": False})
    return "Night mode OFF"


def smooth_transition(monitor, target_gamma, target_brightness, duration=2.0):
    steps = max(10, int(duration * 50))
    delay = duration / steps
    prev_brightness = get_brightness(monitor)
    prev_gamma = get_gamma(monitor)
    for step in range(steps + 1):
        t = step / steps
        t = 0.5 - 0.5 * (3.14159 * t - 1.5708) / 1.5708
        b = prev_brightness + (target_brightness - prev_brightness) * t
        g = tuple(s + (tg - s) * t for s, tg in zip(prev_gamma, target_gamma))
        set_brightness(monitor, b, g)
        time.sleep(delay)


def save_profile(name):
    ensure_dirs()
    profile = {}
    for m in get_monitors():
        profile[m["name"]] = get_brightness(m["name"])
    (PROFILES_DIR / f"{name}.json").write_text(json.dumps(profile, indent=2))
    return f"Profile '{name}' saved"


def load_profile(name):
    path = PROFILES_DIR / f"{name}.json"
    if not path.exists():
        return f"Profile '{name}' not found"
    profile = json.loads(path.read_text())
    for monitor, brightness in profile.items():
        set_brightness(monitor, brightness)
    return f"Profile '{name}' loaded"


def delete_profile(name):
    path = PROFILES_DIR / f"{name}.json"
    if path.exists():
        path.unlink()
        return f"Profile '{name}' deleted"
    return f"Profile '{name}' not found"


def list_profiles():
    ensure_dirs()
    return sorted(p.stem for p in PROFILES_DIR.glob("*.json"))


def load_schedule():
    defaults = {
        "enabled": False,
        "rules": [
            {"time": "07:00", "brightness": 100, "night_mode": False},
            {"time": "21:00", "brightness": 60, "night_mode": True},
            {"time": "23:00", "brightness": 40, "night_mode": True},
        ],
    }
    try:
        if SCHEDULE_FILE.exists():
            return json.loads(SCHEDULE_FILE.read_text())
    except Exception:
        pass
    return defaults


def save_schedule(schedule):
    ensure_dirs()
    SCHEDULE_FILE.write_text(json.dumps(schedule, indent=2))


def apply_schedule():
    schedule = load_schedule()
    if not schedule.get("enabled"):
        return "Schedule is OFF"
    now = datetime.datetime.now().strftime("%H:%M")
    last_rule = None
    for rule in sorted(schedule["rules"], key=lambda r: r["time"]):
        if now >= rule["time"]:
            last_rule = rule
    if last_rule is None:
        last_rule = schedule["rules"][-1]
    for m in get_monitors():
        set_brightness(m["name"], last_rule["brightness"] / 100.0)
    if last_rule.get("night_mode"):
        set_night_mode()
    else:
        set_day_mode()
    return f"Applied {last_rule['time']} rule ({last_rule['brightness']}%)"


def show_schedule():
    schedule = load_schedule()
    lines = [f"\n  Brightness Schedule ({'ON' if schedule.get('enabled') else 'OFF'}):"]
    lines.append("  " + "─" * 40)
    for rule in schedule["rules"]:
        night = " (night mode)" if rule.get("night_mode") else ""
        lines.append(f"  {rule['time']:<10} -> {rule['brightness']}%{night}")
    return "\n".join(lines)


def show_status():
    monitors = get_monitors()
    if not monitors:
        return "  No monitors found"
    lines = ["\n  Monitor           Brightness"]
    lines.append("  " + "─" * 32)
    for m in monitors:
        b = get_brightness(m["name"])
        pct = int(b * 100)
        bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
        lines.append(f"  {m['label'][:18]:<18} {bar} {pct}%")
    return "\n".join(lines)


def show_help():
    return f"""
  {APP_NAME}-win — Monitor Brightness Controller (Windows)

  Usage:
    {APP_NAME} set <percent>            Set brightness (10-200%)
    {APP_NAME} set <monitor> <percent>  Set specific monitor
    {APP_NAME} up [amount]              Increase brightness
    {APP_NAME} down [amount]            Decrease brightness
    {APP_NAME} status                   Show current brightness
    {APP_NAME} list                     List monitors
    {APP_NAME} widget                   Open the GUI
    {APP_NAME} night [temp|preset]      Night mode (warm colors)
    {APP_NAME} day                      Normal mode
    {APP_NAME} profile save|load|list|delete [name]
    {APP_NAME} schedule                 Show brightness schedule
    {APP_NAME} apply-schedule           Apply schedule now
    {APP_NAME} restore                  Restore last saved brightness
    {APP_NAME} help                     Show this help

  Night presets: warm(3500K) hot(2700K) cool(4500K) day(6500K)
  Config & profiles: {CONFIG_DIR}
"""


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]

    if not getattr(ctypes, "windll", None):
        print("  This is the Windows build. On Linux use xbrt.py (xrandr).")
        return

    if len(argv) < 1:
        print(show_status())
        return

    cmd = argv[0].lower()
    args = argv[1:]

    if cmd == "set":
        monitors = get_monitors()
        if len(args) == 1:
            try:
                value = int(args[0]) / 100.0
                apply_brightness(value, monitors)
                print(f"  Brightness: {int(value * 100)}%")
            except ValueError:
                label = args[0]
                for m in monitors:
                    if label in (m["name"], m["label"]) or label in m["name"] or label in m["label"]:
                        print(f"  {m['label']}: {int(get_brightness(m['name']) * 100)}%")
                        break
        elif len(args) == 2:
            label, value_str = args
            for m in monitors:
                if label in (m["name"], m["label"]) or label in m["name"] or label in m["label"]:
                    set_brightness(m["name"], int(value_str) / 100.0)
                    print(f"  {m['label']}: {int(value_str)}%")
                    break

    elif cmd == "up":
        amt = int(args[0]) if args else 10
        for m in get_monitors():
            b = min(2.0, get_brightness(m["name"]) + amt / 100.0)
            set_brightness(m["name"], b)
            print(f"  {m['label']}: {int(b * 100)}%")

    elif cmd == "down":
        amt = int(args[0]) if args else 10
        for m in get_monitors():
            b = max(0.1, get_brightness(m["name"]) - amt / 100.0)
            set_brightness(m["name"], b)
            print(f"  {m['label']}: {int(b * 100)}%")

    elif cmd in ("status", "list"):
        print(show_status())

    elif cmd == "widget":
        this_dir = Path(__file__).resolve().parent
        gui = this_dir / "brightness_gui.py"
        if gui.exists():
            os.execv(sys.executable, [sys.executable, str(gui)])
        else:
            print("  GUI not found.")

    elif cmd == "night":
        if args and args[0] in TEMP_PRESETS:
            print("  " + set_night_mode(preset=args[0]))
        elif args:
            try:
                print("  " + set_night_mode(temperature=int(args[0])))
            except ValueError:
                print(f"  Unknown preset: {args[0]}")
        else:
            print("  " + set_night_mode())

    elif cmd == "day":
        print("  " + set_day_mode())

    elif cmd == "profile":
        sub = args[0] if args else ""
        if sub == "save" and len(args) > 1:
            print("  " + save_profile(args[1]))
        elif sub == "load" and len(args) > 1:
            print("  " + load_profile(args[1]))
        elif sub == "delete" and len(args) > 1:
            print("  " + delete_profile(args[1]))
        elif sub == "list":
            profiles = list_profiles()
            if profiles:
                print("  Saved profiles:\n  " + "  ".join(profiles))
            else:
                print("  No profiles saved")
        else:
            print("  Usage: xbrt profile save|load|list|delete [name]")

    elif cmd == "schedule":
        print(show_schedule())

    elif cmd == "apply-schedule":
        print("  " + apply_schedule())

    elif cmd == "restore":
        restore_brightness()
        print("  Brightness restored from saved config.")

    elif cmd in ("help", "-h", "--help"):
        print(show_help())

    elif cmd == "--version":
        print(f"  {APP_NAME}-win v1.0.0")

    else:
        print(f"  Unknown command: {cmd}")
        print(show_help())


if __name__ == "__main__":
    main()