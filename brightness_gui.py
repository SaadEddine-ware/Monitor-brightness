"""
Brightness GUI — Monitor Brightness Controller for Windows (tkinter).

A lightweight, always-on-top window to control per-monitor brightness
via the Windows gamma ramp. Includes night mode, profiles and hotkeys.
"""

import ctypes
import sys
import tkinter as tk
from tkinter import ttk

import xbrt_win as x

BG = "#1e1e2e"
BG_DARK = "#181825"
BG_DEEPER = "#11111b"
TEXT = "#cdd6f4"
SUB = "#a6adc8"
BLUE = "#89b4fa"
GREEN = "#a6e3a1"
RED = "#f38ba8"
YELLOW = "#f9e2af"
MAUVE = "#cba6f7"
SURFACE = "#313244"
SURFACE2 = "#45475a"


class BrightnessApp:
    def __init__(self, root):
        self.root = root
        self.monitors = {}
        self.vars = {}
        self.labels = {}
        self.night_mode = False
        self.temp = 3500
        self.topmost = tk.BooleanVar(value=True)

        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("xbrt.brightness")
        except Exception:
            pass

        self.build_style()
        self.build_ui()
        self.refresh_monitors()
        self.restore_saved()
        self.root.after(200, self._after_open)

    def build_style(self):
        self.root.configure(bg=BG_DARK)
        self.root.title("Monitor Brightness")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        try:
            self.root.attributes("-alpha", 0.97)
        except Exception:
            pass

    def _after_open(self):
        self.center_window()

    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 4
        self.root.geometry(f"+{x}+{y}")

    def build_ui(self):
        outer = tk.Frame(self.root, bg=BG_DARK)
        outer.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        tk.Label(
            outer, text="⚡ Monitor Brightness", bg=BG_DARK, fg=TEXT,
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")

        tk.Label(
            outer, text="Windows gamma-ramp software control", bg=BG_DARK,
            fg=SUB, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 8))

        self.monitor_area = tk.Frame(outer, bg=BG_DARK)
        self.monitor_area.pack(fill=tk.X)

        self.night_row = tk.Frame(outer, bg=BG_DARK)
        self.night_row.pack(fill=tk.X, pady=(10, 0))

        self.profile_row = tk.Frame(outer, bg=BG_DARK)
        self.profile_row.pack(fill=tk.X, pady=(8, 0))

        self.build_night_ui()
        self.build_profile_ui()

        footer = tk.Frame(outer, bg=BG_DARK)
        footer.pack(fill=tk.X, pady=(10, 0))

        tk.Button(
            footer, text="Restore 100%", command=self.restore_all,
            bg=SURFACE, fg=TEXT, activebackground=SURFACE2,
            activeforeground=TEXT, relief=tk.FLAT, bd=0,
            padx=10, pady=4, font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        ).pack(side=tk.LEFT)

        tk.Checkbutton(
            footer, text="Always on top", variable=self.topmost,
            command=self.toggle_topmost, bg=BG_DARK, fg=SUB,
            activebackground=BG_DARK, activeforeground=TEXT,
            selectcolor=BG_DEEPER, font=("Segoe UI", 9),
        ).pack(side=tk.LEFT, padx=(12, 0))

        tk.Button(
            footer, text="Refresh", command=self.refresh_monitors,
            bg=SURFACE, fg=TEXT, activebackground=SURFACE2,
            activeforeground=TEXT, relief=tk.FLAT, bd=0,
            padx=10, pady=4, font=("Segoe UI", 9), cursor="hand2",
        ).pack(side=tk.RIGHT)

        self.status = tk.Label(
            outer, text="", bg=BG_DARK, fg=GREEN, anchor="w",
            font=("Segoe UI", 9), wraplength=360, justify="left",
        )
        self.status.pack(fill=tk.X, pady=(8, 0))

        self.root.bind("<Escape>", lambda e: self.root.destroy())

    # ── Monitors ────────────────────────────────────────────────

    def refresh_monitors(self):
        for widget in self.monitor_area.winfo_children():
            widget.destroy()
        self.vars.clear()
        self.labels.clear()

        monitors = x.get_monitors()
        if not monitors:
            tk.Label(
                self.monitor_area, text="No monitors found", bg=BG_DARK,
                fg=RED, font=("Segoe UI", 10),
            ).pack(anchor="w", pady=6)
            return

        for m in monitors:
            self.add_monitor(m)

    def add_monitor(self, mon):
        name = mon["name"]
        label = mon["label"] or "Monitor"

        card = tk.Frame(self.monitor_area, bg=BG_DEEPER, bd=0)
        card.pack(fill=tk.X, padx=2, pady=3)

        header = tk.Frame(card, bg=BG_DEEPER)
        header.pack(fill=tk.X, padx=10, pady=(6, 0))

        tk.Label(
            header, text="🖥", bg=BG_DEEPER, fg=BLUE, font=("Segoe UI", 10),
        ).pack(side=tk.LEFT)

        tk.Label(
            header, text=label, bg=BG_DEEPER, fg=TEXT, anchor="w",
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(6, 0))

        pct_label = tk.Label(
            header, text="100%", bg=BG_DEEPER, fg=GREEN,
            font=("Segoe UI", 9, "bold"),
        )
        pct_label.pack(side=tk.RIGHT)

        var = tk.DoubleVar(value=100)
        slider = tk.Scale(
            card, from_=10, to=200, orient=tk.HORIZONTAL,
            variable=var, showvalue=False, bg=BG_DEEPER, fg=TEXT,
            troughcolor=SURFACE, highlightthickness=0, bd=0,
            activebackground=BG_DEEPER, length=360, sliderrelief=tk.FLAT,
            command=lambda v, mon=name, pl=pct_label: self.on_slider(mon, v, pl),
        )
        slider.pack(fill=tk.X, padx=14, pady=(0, 6))

        self.vars[name] = var
        self.labels[name] = pct_label
        self.monitors[name] = mon

        brightness = x.get_brightness(name)
        var.set(brightness * 100)
        pct_label.config(text=f"{int(brightness * 100)}%")

    def on_slider(self, monitor, value, label):
        value = float(value)
        x.set_brightness(monitor, value / 100.0)
        label.config(text=f"{int(round(value))}%")
        self.status.config(text=f"{self.short_label(monitor)}: {int(round(value))}%")

    def restore_all(self):
        for name in list(self.vars):
            self.vars[name].set(100)
            x.set_brightness(name, 1.0)
            self.labels[name].config(text="100%")
        self.status.config(text="All monitors set to 100%")

    def short_label(self, monitor):
        return self.monitors.get(monitor, {}).get("label", "").split("(")[0]

    # ── Night mode ──────────────────────────────────────────────

    def build_night_ui(self):
        frame = self.night_row

        tk.Label(
            frame, text="🌙", bg=BG_DARK, font=("Segoe UI", 12),
        ).pack(side=tk.LEFT)

        self.night_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            frame, text="Night mode", variable=self.night_var,
            command=self.toggle_night, bg=BG_DARK, fg=TEXT,
            activebackground=BG_DARK, activeforeground=TEXT,
            selectcolor=BG_DEEPER, font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(6, 8))

        card = tk.Frame(frame, bg=BG_DEEPER, bd=0)
        card.pack(side=tk.LEFT, fill=tk.X, expand=True)

        top = tk.Frame(card, bg=BG_DEEPER)
        top.pack(fill=tk.X, padx=10, pady=(4, 0))
        tk.Label(
            top, text="Temperature", bg=BG_DEEPER, fg=SUB,
            font=("Segoe UI", 8),
        ).pack(side=tk.LEFT)
        self.temp_label = tk.Label(
            top, text="3500K", bg=BG_DEEPER, fg=YELLOW,
            font=("Segoe UI", 8, "bold"),
        )
        self.temp_label.pack(side=tk.RIGHT)

        self.temp_var = tk.IntVar(value=3500)
        tk.Scale(
            card, from_=2700, to=6500, orient=tk.HORIZONTAL,
            variable=self.temp_var, showvalue=False, bg=BG_DEEPER, fg=TEXT,
            troughcolor=SURFACE, highlightthickness=0, bd=0,
            activebackground=BG_DEEPER, length=200, sliderrelief=tk.FLAT,
            command=lambda v: self.on_temp(float(v)),
        ).pack(padx=14, pady=(0, 4))

        presets = tk.Frame(card, bg=BG_DEEPER)
        presets.pack(pady=(0, 6))
        for label, preset in [("Hot", "hot"), ("Warm", "warm"), ("Day", "day")]:
            tk.Button(
                presets, text=label, command=lambda p=preset: self.preset(p),
                bg=SURFACE, fg=TEXT, activebackground=SURFACE2,
                activeforeground=TEXT, relief=tk.FLAT, bd=0,
                padx=8, pady=2, font=("Segoe UI", 8), cursor="hand2",
            ).pack(side=tk.LEFT, padx=2)

    def toggle_night(self):
        if self.night_var.get():
            x.set_night_mode(temperature=self.temp_var.get(), fade=False)
            self.status.config(text=f"Night mode ON ({self.temp_var.get()}K)")
            self.sync_sliders()
        else:
            x.set_day_mode(fade=False)
            self.status.config(text="Night mode OFF")
            self.sync_sliders()

    def on_temp(self, value):
        if self.night_var.get():
            x.set_night_mode(temperature=int(value), fade=False)
        self.temp_label.config(text=f"{int(value)}K")
        self.sync_sliders()

    def preset(self, preset):
        if preset == "day":
            self.night_var.set(False)
            x.set_day_mode(fade=False)
            self.temp_var.set(6500)
            self.temp_label.config(text="6500K")
            self.status.config(text="Day mode (6500K)")
        else:
            temp = x.TEMP_PRESETS[preset]
            self.night_var.set(True)
            self.temp_var.set(temp)
            self.temp_label.config(text=f"{temp}K")
            x.set_night_mode(preset=preset, fade=False)
            self.status.config(text=f"Night mode: {preset} ({temp}K)")
        self.sync_sliders()

    def sync_sliders(self):
        for name in list(self.vars):
            b = x.get_brightness(name)
            self.vars[name].set(b * 100)
            self.labels[name].config(text=f"{int(b * 100)}%")

    def toggle_topmost(self):
        self.root.attributes("-topmost", bool(self.topmost.get()))

    # ── Profiles ────────────────────────────────────────────────

    def build_profile_ui(self):
        frame = self.profile_row

        tk.Label(
            frame, text="💾", bg=BG_DARK, font=("Segoe UI", 12),
        ).pack(side=tk.LEFT)

        self.profile_entry = tk.Entry(
            frame, bg=BG_DEEPER, fg=TEXT, insertbackground=TEXT,
            relief=tk.FLAT, width=12, font=("Segoe UI", 9),
        )
        self.profile_entry.insert(0, "profile")
        self.profile_entry.pack(side=tk.LEFT, padx=(6, 4), ipady=2)

        tk.Button(
            frame, text="Save", command=self.save_profile,
            bg=SURFACE, fg=GREEN, activebackground=SURFACE2,
            activeforeground=GREEN, relief=tk.FLAT, bd=0,
            padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side=tk.LEFT, padx=1)

        self.profile_cb = ttk.Combobox(
            frame, state="readonly", width=12, font=("Segoe UI", 9),
        )
        self.profile_cb.pack(side=tk.LEFT, padx=(8, 4))
        self.profile_cb.bind("<<ComboboxSelected>>", lambda e: self.load_profile())
        self.reload_profile_list()

        tk.Button(
            frame, text="Load", command=self.load_profile,
            bg=SURFACE, fg=BLUE, activebackground=SURFACE2,
            activeforeground=BLUE, relief=tk.FLAT, bd=0,
            padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side=tk.LEFT, padx=1)

        tk.Button(
            frame, text="Del", command=self.delete_profile,
            bg=SURFACE, fg=RED, activebackground=SURFACE2,
            activeforeground=RED, relief=tk.FLAT, bd=0,
            padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2",
        ).pack(side=tk.LEFT, padx=1)

    def reload_profile_list(self):
        try:
            self.profile_cb["values"] = x.list_profiles()
        except Exception:
            pass

    def save_profile(self):
        name = self.profile_entry.get().strip() or "profile"
        x.save_profile(name)
        self.reload_profile_list()
        self.profile_cb.set(name)
        self.status.config(text=f"Profile '{name}' saved")

    def load_profile(self):
        name = self.profile_cb.get()
        if not name:
            return
        msg = x.load_profile(name)
        self.sync_sliders()
        self.status.config(text=msg)

    def delete_profile(self):
        name = self.profile_cb.get()
        if not name:
            return
        msg = x.delete_profile(name)
        self.reload_profile_list()
        self.profile_cb.set("")
        self.status.config(text=msg)

    # ── Persistence ─────────────────────────────────────────────

    def restore_saved(self):
        config = x.load_config()
        saved = config.get("monitors", {})
        for name, var in self.vars.items():
            if name in saved:
                var.set(saved[name] * 100)
                self.labels[name].config(text=f"{int(saved[name] * 100)}%")
        if config.get("night_mode"):
            self.status.config(text="Restored saved settings (night mode was on)")
        else:
            self.status.config(text="Settings restored")


def main():
    root = tk.Tk()
    BrightnessApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()