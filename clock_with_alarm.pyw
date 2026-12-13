import datetime
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, font, messagebox
import traceback

try:
    import winsound
except ImportError:
    winsound = None

APPDATA_DIR = os.environ.get("APPDATA") or os.path.expanduser("~")
CONFIG_DIR = os.path.join(APPDATA_DIR, "FloatingClock")
CONFIG_PATH = os.path.join(CONFIG_DIR, "clock_config.json")

DEFAULT_CONFIG = {
    "x": 100,
    "y": 100,
    "width": 210,
    "height": 82,
    "use_24h": False,
    "show_seconds": True,
    "alpha": 0.90,
    "sound_path": None,
    "alarms": [],
}


class FloatingClock:
    def __init__(self, root):
        self.root = root
        self.root.title("Floating Clock")
        self.alarm_window = None
        self.menu_open = False
        self._dragging = False

        self.cfg = self._load_config()

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", float(self.cfg.get("alpha", 0.90)))

        self.bg_color = "#18181B"
        self.border_color = "#3F3F46"
        self.time_color = "#FAFAFA"
        self.date_color = "#A1A1AA"
        self.accent_color = "#F59E0B"

        width = int(self.cfg.get("width", 210))
        height = int(self.cfg.get("height", 82))
        x = int(self.cfg.get("x", 100))
        y = int(self.cfg.get("y", 100))

        self.cfg["x"] = x
        self.cfg["y"] = y
        self.cfg["width"] = width
        self.cfg["height"] = height

        self.root.configure(bg=self.border_color)
        self.root.geometry(f"{width}x{height}{x:+d}{y:+d}")

        self.container = tk.Frame(self.root, bg=self.bg_color)
        self.container.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self.time_font = font.Font(family="Segoe UI", size=24, weight="bold")
        self.date_font = font.Font(family="Segoe UI", size=9)

        self.time_label = tk.Label(
            self.container,
            text="",
            font=self.time_font,
            bg=self.bg_color,
            fg=self.time_color,
        )
        self.time_label.pack(expand=True, fill=tk.BOTH, pady=(4, 0))

        self.date_label = tk.Label(
            self.container,
            text="",
            font=self.date_font,
            bg=self.bg_color,
            fg=self.date_color,
        )
        self.date_label.pack(pady=(0, 6))

        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.resize_edge = None
        self.resize_start_x = 0
        self.resize_start_y = 0
        self.start_x = x
        self.start_y = y
        self.start_w = width
        self.start_h = height

        for widget in (self.container, self.time_label, self.date_label):
            widget.bind("<Button-1>", self.start_drag)
            widget.bind("<B1-Motion>", self.on_drag)
            widget.bind("<ButtonRelease-1>", self.on_release)
            widget.bind("<Button-3>", self.show_menu)

        self._create_resize_handles()
        self._apply_font_sizes(width, height)

        # Clean context menu
        self.menu = tk.Menu(
            self.root,
            tearoff=0,
            bg="#27272A",
            fg="#FAFAFA",
            activebackground="#3F3F46",
            activeforeground="#FFFFFF",
            bd=1,
            font=("Segoe UI", 9),
        )
        self.menu.add_command(label="Alarms & Reminders", command=self.open_alarms_window)
        self.menu.add_command(label="Test Ping", command=self.play_ping)
        self.menu.add_command(label="Stop Ping", command=self.stop_ping)
        self.menu.add_command(label="Select Alarm Sound...", command=self.choose_alarm_sound)
        self.menu.add_command(label="Use Default Sound", command=self.reset_alarm_sound)
        self.menu.add_separator()
        self.menu.add_command(label="Toggle 12h / 24h", command=self.toggle_24h)
        self.menu.add_command(label="Toggle Seconds", command=self.toggle_seconds)
        self.menu.add_separator()
        self.menu.add_command(label="Opacity: 100%", command=lambda: self.set_opacity(1.0))
        self.menu.add_command(label="Opacity: 85%", command=lambda: self.set_opacity(0.85))
        self.menu.add_command(label="Opacity: 60%", command=lambda: self.set_opacity(0.60))
        self.menu.add_separator()
        self.menu.add_command(label="Reset Position", command=self.reset_window)
        self.menu.add_command(label="Exit", command=self.close_app)
        self.menu.bind("<Unmap>", lambda e: setattr(self, "menu_open", False))

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)
        self.update_clock()

    def _load_config(self):
        data = DEFAULT_CONFIG.copy()
        data["alarms"] = []
        try:
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data.update(loaded)
                    if not isinstance(data.get("alarms"), list):
                        data["alarms"] = []
        except Exception:
            pass
        return data

    def _save_config(self):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            w = int(self.cfg.get("width", self.root.winfo_width()))
            h = int(self.cfg.get("height", self.root.winfo_height()))
            x = int(self.cfg.get("x", self.root.winfo_x()))
            y = int(self.cfg.get("y", self.root.winfo_y()))
            if w > 1 and h > 1:
                self.cfg["x"] = x
                self.cfg["y"] = y
                self.cfg["width"] = w
                self.cfg["height"] = h
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(self.cfg, f, indent=2)
        except Exception:
            messagebox.showerror("Save Error", traceback.format_exc())

    def _apply_font_sizes(self, width, height):
        time_size = max(12, min(int(height * 0.34), int(width * 0.13)))
        date_size = max(7, min(int(height * 0.13), int(width * 0.05)))
        self.time_font.configure(size=time_size)
        self.date_font.configure(size=date_size)

    def _create_resize_handles(self):
        edge_size = 6
        corner_size = 14

        edge_zones = [
            ("n", {"relx": 0.0, "rely": 0.0, "relwidth": 1.0, "height": edge_size, "anchor": "nw"}, "sb_v_double_arrow"),
            ("s", {"relx": 0.0, "rely": 1.0, "relwidth": 1.0, "height": edge_size, "anchor": "sw"}, "sb_v_double_arrow"),
            ("w", {"relx": 0.0, "rely": 0.0, "width": edge_size, "relheight": 1.0, "anchor": "nw"}, "sb_h_double_arrow"),
            ("e", {"relx": 1.0, "rely": 0.0, "width": edge_size, "relheight": 1.0, "anchor": "ne"}, "sb_h_double_arrow"),
        ]

        corner_zones = [
            ("nw", {"relx": 0.0, "rely": 0.0, "width": corner_size, "height": corner_size, "anchor": "nw"}, "size_nw_se"),
            ("ne", {"relx": 1.0, "rely": 0.0, "width": corner_size, "height": corner_size, "anchor": "ne"}, "size_ne_sw"),
            ("sw", {"relx": 0.0, "rely": 1.0, "width": corner_size, "height": corner_size, "anchor": "sw"}, "size_ne_sw"),
            ("se", {"relx": 1.0, "rely": 1.0, "width": corner_size, "height": corner_size, "anchor": "se"}, "size_nw_se"),
        ]

        for edge, place_opts, cursor_name in edge_zones:
            handle = tk.Frame(self.container, bg=self.bg_color, cursor=cursor_name)
            handle.place(**place_opts)
            handle.bind("<Button-1>", lambda e, ed=edge: self.start_resize(e, ed))
            handle.bind("<B1-Motion>", self.on_resize)
            handle.bind("<ButtonRelease-1>", self.on_release)
            handle.bind("<Button-3>", self.show_menu)

        for edge, place_opts, cursor_name in corner_zones:
            handle = tk.Frame(self.container, bg=self.bg_color, cursor=cursor_name)
            handle.place(**place_opts)
            handle.lift()
            handle.bind("<Button-1>", lambda e, ed=edge: self.start_resize(e, ed))
            handle.bind("<B1-Motion>", self.on_resize)
            handle.bind("<ButtonRelease-1>", self.on_release)
            handle.bind("<Button-3>", self.show_menu)

    # --- Alarms & Reminders ---
    def _parse_time_input(self, raw_text):
        cleaned = raw_text.strip().upper()
        for fmt in ("%H:%M", "%I:%M %p", "%I:%M%p"):
            try:
                parsed = datetime.datetime.strptime(cleaned, fmt)
                return parsed.strftime("%H:%M")
            except ValueError:
                continue
        return None

    def open_alarms_window(self):
        if self.alarm_window is not None and self.alarm_window.winfo_exists():
            self.alarm_window.lift()
            return

        win = tk.Toplevel(self.root)
        self.alarm_window = win
        win.title("Alarms & Reminders")
        win.configure(bg="#18181B")
        win.geometry("380x310")
        win.attributes("-topmost", True)

        form = tk.Frame(win, bg="#18181B")
        form.pack(fill=tk.X, padx=12, pady=(12, 8))

        tk.Label(form, text="Time (18:50 or 6:50 PM):", bg="#18181B", fg="#E4E4E7", font=("Segoe UI", 9)).grid(
            row=0, column=0, sticky="w", pady=(0, 4)
        )
        time_entry = tk.Entry(form, bg="#27272A", fg="#FAFAFA", insertbackground="#FAFAFA", bd=0, font=("Segoe UI", 10))
        time_entry.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 4))

        tk.Label(form, text="Note:", bg="#18181B", fg="#E4E4E7", font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="w"
        )
        note_entry = tk.Entry(form, bg="#27272A", fg="#FAFAFA", insertbackground="#FAFAFA", bd=0, font=("Segoe UI", 10))
        note_entry.grid(row=1, column=1, sticky="ew", padx=(8, 0))
        form.columnconfigure(1, weight=1)

        listbox = tk.Listbox(
            win,
            bg="#27272A",
            fg="#FAFAFA",
            selectbackground="#3F3F46",
            font=("Segoe UI", 10),
            bd=0,
            highlightthickness=0,
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)

        def refresh_list():
            listbox.delete(0, tk.END)
            for idx, item in enumerate(self.cfg["alarms"], start=1):
                state = "ON" if item.get("enabled", True) else "OFF"
                listbox.insert(tk.END, f"{idx}. [{state}] {item['time']} — {item.get('label', 'Reminder')}")

        def add_alarm(event=None):
            normalized = self._parse_time_input(time_entry.get())
            if not normalized:
                messagebox.showwarning("Invalid Time", "Use 24h like 18:50 or 12h like 6:50 PM.", parent=win)
                return
            label = note_entry.get().strip() or "Reminder"
            self.cfg["alarms"].append(
                {
                    "id": str(datetime.datetime.now().timestamp()),
                    "time": normalized,
                    "label": label,
                    "enabled": True,
                    "last_fired": None,
                }
            )
            self._save_config()
            time_entry.delete(0, tk.END)
            note_entry.delete(0, tk.END)
            refresh_list()

        def toggle_selected():
            sel = listbox.curselection()
            if not sel:
                return
            alarm = self.cfg["alarms"][sel[0]]
            alarm["enabled"] = not alarm.get("enabled", True)
            alarm["last_fired"] = None
            self._save_config()
            refresh_list()

        def delete_selected():
            sel = listbox.curselection()
            if not sel:
                return
            del self.cfg["alarms"][sel[0]]
            self._save_config()
            refresh_list()

        note_entry.bind("<Return>", add_alarm)
        time_entry.bind("<Return>", add_alarm)

        btn_row = tk.Frame(win, bg="#18181B")
        btn_row.pack(fill=tk.X, padx=12, pady=(0, 12))

        tk.Button(btn_row, text="Add Alarm", command=add_alarm).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(btn_row, text="Toggle ON/OFF", command=toggle_selected).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(btn_row, text="Delete", command=delete_selected).pack(side=tk.LEFT)

        refresh_list()

    def choose_alarm_sound(self):
        was_topmost = bool(self.root.attributes("-topmost"))
        try:
            self.root.attributes("-topmost", False)
            selected = filedialog.askopenfilename(
                parent=self.root,
                title="Select Alarm Sound",
                filetypes=[("WAV Audio Files", "*.wav"), ("All Files", "*.*")],
            )
        finally:
            self.root.attributes("-topmost", was_topmost)

        if selected:
            self.cfg["sound_path"] = selected
            self._save_config()
            messagebox.showinfo("Alarm Sound Set", f"Using:\n{selected}", parent=self.root)

    def reset_alarm_sound(self):
        self.cfg["sound_path"] = None
        self._save_config()
        messagebox.showinfo("Alarm Sound Reset", "Using Windows default sound.", parent=self.root)

    def play_ping(self):
        custom_path = self.cfg.get("sound_path")
        if winsound is not None:
            if custom_path and os.path.isfile(custom_path):
                try:
                    winsound.PlaySound(
                        custom_path,
                        winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                    )
                    return
                except Exception:
                    pass
            try:
                winsound.PlaySound(
                    "SystemExclamation",
                    winsound.SND_ALIAS | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
                return
            except Exception:
                pass
        self.root.bell()

    def stop_ping(self):
        if winsound is not None:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def _trigger_alarm(self, alarm, stamp):
        alarm["last_fired"] = stamp
        self._save_config()
        self.play_ping()

        alert = tk.Toplevel(self.root)
        alert.title("Reminder Ping")
        alert.attributes("-topmost", True)
        alert.configure(bg="#18181B")
        alert.geometry("300x155")

        tk.Label(
            alert,
            text=alarm["time"],
            font=("Segoe UI", 18, "bold"),
            bg="#18181B",
            fg=self.accent_color,
        ).pack(pady=(14, 2))

        tk.Label(
            alert,
            text=alarm.get("label", "Reminder"),
            font=("Segoe UI", 11),
            bg="#18181B",
            fg="#FAFAFA",
            wraplength=260,
        ).pack(pady=(0, 12))

        def snooze():
            self.stop_ping()
            snooze_dt = datetime.datetime.now() + datetime.timedelta(minutes=5)
            alarm["time"] = snooze_dt.strftime("%H:%M")
            alarm["enabled"] = True
            alarm["last_fired"] = None
            self._save_config()
            alert.destroy()

        def dismiss():
            self.stop_ping()
            alert.destroy()

        alert.protocol("WM_DELETE_WINDOW", dismiss)

        btn_frame = tk.Frame(alert, bg="#18181B")
        btn_frame.pack()
        tk.Button(btn_frame, text="Snooze 5m", command=snooze).pack(side=tk.LEFT, padx=6)
        tk.Button(btn_frame, text="Dismiss", command=dismiss).pack(side=tk.LEFT, padx=6)

    def _check_alarms(self, now_dt):
        current_hm = now_dt.strftime("%H:%M")
        stamp = now_dt.strftime("%Y-%m-%d %H:%M")
        for alarm in self.cfg.get("alarms", []):
            if alarm.get("enabled", True) and alarm.get("time") == current_hm and alarm.get("last_fired") != stamp:
                self._trigger_alarm(alarm, stamp)

    # --- Drag Logic ---
    def start_drag(self, event):
        self._dragging = True
        self.drag_offset_x = event.x_root - self.root.winfo_x()
        self.drag_offset_y = event.y_root - self.root.winfo_y()

    def on_drag(self, event):
        if not self._dragging:
            return
        x = event.x_root - self.drag_offset_x
        y = event.y_root - self.drag_offset_y

        if event.state & 0x0001:
            snap = 16
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            ww = self.root.winfo_width()
            wh = self.root.winfo_height()
            if abs(x) < snap:
                x = 0
            elif abs((x + ww) - sw) < snap:
                x = sw - ww
            if abs(y) < snap:
                y = 0
            elif abs((y + wh) - sh) < snap:
                y = sh - wh

        self.root.geometry(f"{x:+d}{y:+d}")
        self.cfg["x"] = x
        self.cfg["y"] = y

    # --- Resize Logic ---
    def start_resize(self, event, edge):
        self.resize_edge = edge
        self.resize_start_x = event.x_root
        self.resize_start_y = event.y_root
        self.start_x = self.root.winfo_x()
        self.start_y = self.root.winfo_y()
        self.start_w = self.root.winfo_width()
        self.start_h = self.root.winfo_height()

    def on_resize(self, event):
        if not self.resize_edge:
            return

        min_w, min_h = 130, 55
        dx = event.x_root - self.resize_start_x
        dy = event.y_root - self.resize_start_y

        new_x, new_y = self.start_x, self.start_y
        new_w, new_h = self.start_w, self.start_h

        if "e" in self.resize_edge:
            new_w = max(min_w, self.start_w + dx)
        if "s" in self.resize_edge:
            new_h = max(min_h, self.start_h + dy)
        if "w" in self.resize_edge:
            clamped_w = max(min_w, self.start_w - dx)
            new_x = self.start_x + (self.start_w - clamped_w)
            new_w = clamped_w
        if "n" in self.resize_edge:
            clamped_h = max(min_h, self.start_h - dy)
            new_y = self.start_y + (self.start_h - clamped_h)
            new_h = clamped_h

        self.root.geometry(f"{new_w}x{new_h}{new_x:+d}{new_y:+d}")
        self.cfg["x"] = new_x
        self.cfg["y"] = new_y
        self.cfg["width"] = new_w
        self.cfg["height"] = new_h
        self._apply_font_sizes(new_w, new_h)

    def on_release(self, event):
        self._dragging = False
        self.resize_edge = None
        self._save_config()

    def reset_window(self, event=None):
        self.cfg["x"] = DEFAULT_CONFIG["x"]
        self.cfg["y"] = DEFAULT_CONFIG["y"]
        self.cfg["width"] = DEFAULT_CONFIG["width"]
        self.cfg["height"] = DEFAULT_CONFIG["height"]
        self.root.geometry(
            f"{DEFAULT_CONFIG['width']}x{DEFAULT_CONFIG['height']}"
            f"{DEFAULT_CONFIG['x']:+d}{DEFAULT_CONFIG['y']:+d}"
        )
        self._apply_font_sizes(DEFAULT_CONFIG["width"], DEFAULT_CONFIG["height"])
        self._save_config()

    # --- Menu Actions ---
    def show_menu(self, event):
        self.menu_open = True
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def toggle_24h(self):
        self.cfg["use_24h"] = not self.cfg["use_24h"]
        self._save_config()
        self.update_clock()

    def toggle_seconds(self):
        self.cfg["show_seconds"] = not self.cfg["show_seconds"]
        self._save_config()
        self.update_clock()

    def set_opacity(self, alpha):
        self.cfg["alpha"] = alpha
        self.root.attributes("-alpha", alpha)
        self._save_config()

    def close_app(self):
        self.stop_ping()
        self._save_config()
        self.root.destroy()

    # --- Clock Loop ---
    def update_clock(self):
        try:
            now_dt = datetime.datetime.now()

            if self.cfg.get("use_24h", False):
                fmt = "%H:%M:%S" if self.cfg.get("show_seconds", True) else "%H:%M"
            else:
                fmt = "%I:%M:%S %p" if self.cfg.get("show_seconds", True) else "%I:%M %p"

            now_time = now_dt.strftime(fmt).lstrip("0")
            now_date = now_dt.strftime("%a, %d %b %Y")

            self.time_label.config(text=now_time)
            self.date_label.config(text=now_date)

            self._check_alarms(now_dt)

            if not self.menu_open:
                self.root.attributes("-topmost", True)
            self.root.after(250, self.update_clock)
        except Exception:
            messagebox.showerror("Clock Error", traceback.format_exc())


if __name__ == "__main__":
    root = tk.Tk()
    try:
        app = FloatingClock(root)
        root.mainloop()
    except Exception:
        messagebox.showerror("Startup Error", traceback.format_exc())