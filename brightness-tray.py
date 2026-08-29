#!/usr/bin/env python3
"""
Monitor Brightness — System Tray Controller
A small floating widget for quick brightness control.
"""

import os
import sys
import subprocess
import json
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    print("  tkinter not available. Install python3-tk:")
    print("  sudo apt install python3-tk")
    sys.exit(1)

CONFIG_FILE = Path.home() / ".brightness_config.json"


def get_monitors():
    """Get connected monitors."""
    try:
        result = subprocess.run(
            ["xrandr", "--listmonitors"],
            capture_output=True, text=True, timeout=5
        )
        monitors = []
        for line in result.stdout.strip().split("\n")[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                name = parts[1].lstrip("+*")
                monitors.append(name)
        return monitors
    except Exception:
        return []


def get_brightness(monitor):
    """Get current brightness (0.0 - 2.0)."""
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
    """Set brightness (0.1 - 2.0)."""
    value = max(0.1, min(2.0, value))
    try:
        subprocess.run(
            ["xrandr", "--output", monitor, "--brightness", str(value)],
            capture_output=True, timeout=5
        )
        save_config(monitor, value)
        return True
    except Exception:
        return False


def load_config():
    try:
        if CONFIG_FILE.exists():
            return json.loads(CONFIG_FILE.read_text())
    except Exception:
        pass
    return {}


def save_config(monitor, brightness):
    config = load_config()
    config[monitor] = brightness
    try:
        CONFIG_FILE.write_text(json.dumps(config, indent=2))
    except Exception:
        pass


class BrightnessWidget:
    """Floating brightness control widget."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Brightness")
        self.root.geometry("320x120")
        self.root.configure(bg="#1e1e2e")
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)

        # Make it semi-transparent on supported systems
        try:
            self.root.attributes("-alpha", 0.95)
        except Exception:
            pass

        self.monitors = get_monitors()
        self.sliders = {}
        self.labels = {}

        self.build_ui()
        self.center_window()

    def center_window(self):
        """Center the widget on screen."""
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 4
        self.root.geometry(f"+{x}+{y}")

    def build_ui(self):
        """Build the control panel."""
        # Title
        title = tk.Label(
            self.root, text="⚡ Monitor Brightness",
            bg="#1e1e2e", fg="#cdd6f4",
            font=("monospace", 11, "bold")
        )
        title.pack(pady=(8, 4))

        # Monitor sliders
        for i, monitor in enumerate(self.monitors):
            self.add_slider(monitor, i)

        if not self.monitors:
            label = tk.Label(
                self.root, text="No monitors found",
                bg="#1e1e2e", fg="#f38ba8",
                font=("monospace", 10)
            )
            label.pack(pady=10)

    def add_slider(self, monitor, row):
        """Add a brightness slider for a monitor."""
        frame = tk.Frame(self.root, bg="#1e1e2e")
        frame.pack(fill=tk.X, padx=12, pady=2)

        # Monitor name
        name_label = tk.Label(
            frame, text=monitor, bg="#1e1e2e", fg="#a6adc8",
            font=("monospace", 9), width=10, anchor="w"
        )
        name_label.pack(side=tk.LEFT)

        # Current brightness
        current = get_brightness(monitor)
        pct = int(current * 100)

        pct_label = tk.Label(
            frame, text=f"{pct}%", bg="#1e1e2e", fg="#a6e3a1",
            font=("monospace", 9, "bold"), width=4, anchor="e"
        )
        pct_label.pack(side=tk.RIGHT)

        # Slider
        slider_var = tk.DoubleVar(value=pct)
        slider = tk.Scale(
            frame, from_=10, to=200, orient=tk.HORIZONTAL,
            variable=slider_var, showvalue=False,
            bg="#1e1e2e", fg="#cdd6f4",
            troughcolor="#313244", highlightthickness=0,
            sliderrelief=tk.FLAT, length=180,
            command=lambda v, m=monitor, pl=pct_label: self.on_change(m, v, pl)
        )
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))

        self.sliders[monitor] = slider
        self.labels[monitor] = pct_label

    def on_change(self, monitor, value, label):
        """Handle slider change."""
        brightness = float(value) / 100.0
        set_brightness(monitor, brightness)
        label.config(text=f"{int(value)}%")

    def run(self):
        """Start the widget."""
        self.root.mainloop()


class BrightnessTray:
    """System tray icon with brightness control."""

    def __init__(self):
        self.monitors = get_monitors()

        # Try pystray first (better integration)
        try:
            import pystray
            from PIL import Image, ImageDraw
            self.has_pystray = True
        except ImportError:
            self.has_pystray = False

        if self.has_pystray:
            self.run_tray()
        else:
            # Fall back to simple window
            self.run_window()

    def create_icon(self):
        """Create a simple tray icon."""
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        # Draw a monitor shape
        draw.rectangle([8, 12, 56, 44], fill="#cdd6f4", outline="#89b4fa")
        draw.rectangle([24, 44, 40, 52], fill="#cdd6f4")
        # Draw brightness bar
        pct = int(get_brightness(self.monitors[0]) * 100) if self.monitors else 50
        bar_width = int(40 * pct / 200)
        draw.rectangle([12, 16, 12 + bar_width, 40], fill="#a6e3a1")
        return img

    def run_tray(self):
        """Run as system tray icon."""
        import pystray
        from PIL import Image, ImageDraw

        def create_menu():
            items = []
            for monitor in self.monitors:
                current = int(get_brightness(monitor) * 100)
                items.append(pystray.MenuItem(
                    f"{monitor}: {current}%",
                    lambda: None, enabled=False
                ))
                # Brightness submenu
                submenu = []
                for pct in [25, 50, 75, 100, 125, 150]:
                    submenu.append(pystray.MenuItem(
                        f"{pct}%",
                        lambda m=monitor, p=pct: set_brightness(m, p / 100.0)
                    ))
                items.append(pystray.Menu(*submenu))
            items.append(pystray.Menu.SEPARATOR)
            items.append(pystray.MenuItem("Open Controls", lambda: self.open_controls()))
            items.append(pystray.Menu.SEPARATOR)
            items.append(pystray.MenuItem("Quit", lambda: icon.stop()))
            return pystray.Menu(*items)

        icon = pystray.Icon(
            "brightness",
            self.create_icon(),
            "Monitor Brightness",
            create_menu()
        )
        self.tray_icon = icon
        icon.run()

    def open_controls(self):
        """Open the floating widget."""
        widget = BrightnessWidget()
        widget.run()

    def run_window(self):
        """Run as a simple window (fallback)."""
        widget = BrightnessWidget()
        widget.run()


def main():
    """Main entry point."""
    if len(sys.argv) > 1 and sys.argv[1] == "--widget":
        # Direct widget mode
        widget = BrightnessWidget()
        widget.run()
    else:
        # Try tray, fall back to widget
        BrightnessTray()


if __name__ == "__main__":
    main()
