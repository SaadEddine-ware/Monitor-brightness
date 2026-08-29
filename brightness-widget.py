#!/usr/bin/env python3
"""
Brightness Control — Floating Widget
Small, always-on-top control panel for monitor brightness.
"""

import os
import sys
import subprocess
import json
from pathlib import Path

try:
    import tkinter as tk
except ImportError:
    print("  sudo apt install python3-tk")
    sys.exit(1)

CONFIG = Path.home() / ".brightness_config.json"


def xrandr(args):
    try:
        r = subprocess.run(["xrandr"] + args, capture_output=True, text=True, timeout=5)
        return r.stdout
    except:
        return ""


def get_monitors():
    out = xrandr(["--listmonitors"])
    monitors = []
    for line in out.strip().split("\n")[1:]:
        parts = line.strip().split()
        if len(parts) >= 2:
            monitors.append(parts[1].lstrip("+*"))
    return monitors


def get_brightness(monitor):
    out = xrandr(["--verbose"])
    in_m = False
    for line in out.split("\n"):
        if monitor in line and "connected" in line:
            in_m = True
        elif in_m and "Brightness:" in line:
            try:
                return float(line.split(":")[1].strip())
            except:
                pass
    return 1.0


def set_brightness(monitor, value):
    value = max(0.1, min(2.0, value))
    xrandr(["--output", monitor, "--brightness", str(value)])
    # Save config
    try:
        cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    except:
        cfg = {}
    cfg[monitor] = value
    CONFIG.write_text(json.dumps(cfg))


class BrightnessApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Brightness")
        self.root.configure(bg="#1a1a2e")
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(False)  # Keep window decorations for XFCE
        self.root.geometry("340x90")
        self.root.resizable(False, False)

        # Center on screen
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{sw - 360}+50")  # Top-right corner

        self.monitors = get_monitors()
        self.build_ui()

    def build_ui(self):
        # Title bar
        bar = tk.Frame(self.root, bg="#181825", height=30)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        title = tk.Label(bar, text="⚡ Brightness", bg="#181825", fg="#cdd6f4",
                        font=("monospace", 10, "bold"))
        title.pack(side=tk.LEFT, padx=10, pady=5)

        # Close button
        close_btn = tk.Label(bar, text="✕", bg="#181825", fg="#6c7086",
                            font=("monospace", 10), cursor="hand2")
        close_btn.pack(side=tk.RIGHT, padx=10)
        close_btn.bind("<Button-1>", lambda e: self.root.destroy())

        # Content
        content = tk.Frame(self.root, bg="#1a1a2e")
        content.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        for i, monitor in enumerate(self.monitors):
            self.add_monitor_control(content, monitor, i)

        if not self.monitors:
            tk.Label(content, text="No monitors found", bg="#1a1a2e",
                    fg="#f38ba8", font=("monospace", 9)).pack(pady=10)

    def add_monitor_control(self, parent, monitor, row):
        frame = tk.Frame(parent, bg="#1a1a2e")
        frame.pack(fill=tk.X, pady=2)

        # Monitor name
        is_vga = "VGA" in monitor
        color = "#a6e3a1" if is_vga else "#a6adc8"
        icon = "🖥" if is_vga else "💻"

        tk.Label(frame, text=f"{icon} {monitor}", bg="#1a1a2e", fg=color,
                font=("monospace", 9), width=12, anchor="w").pack(side=tk.LEFT)

        # Current value
        current = get_brightness(monitor)
        pct = int(current * 100)

        var = tk.DoubleVar(value=pct)
        val_label = tk.Label(frame, text=f"{pct}%", bg="#1a1a2e", fg="#a6e3a1",
                            font=("monospace", 9, "bold"), width=4)
        val_label.pack(side=tk.RIGHT)

        # Slider
        slider = tk.Scale(frame, from_=10, to=200, orient=tk.HORIZONTAL,
                         variable=var, showvalue=False, bg="#1a1a2e",
                         troughcolor="#313244", highlightthickness=0,
                         sliderrelief=tk.FLAT, length=180,
                         command=lambda v, m=monitor, l=val_label: self.onChange(m, v, l))
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))

    def onChange(self, monitor, value, label):
        brightness = float(value) / 100.0
        set_brightness(monitor, brightness)
        label.config(text=f"{int(value)}%")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = BrightnessApp()
    app.run()
