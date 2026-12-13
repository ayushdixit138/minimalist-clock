# Minimalist Clock

A lightweight, offline, borderless desktop clock built with Python and `tkinter`. Designed to stay unobtrusively on top of your workspace with built-in alarms, custom `.wav` sound support, edge/corner resizing, and automatic state persistence.

## Features

- **Borderless Always-on-Top Overlay:** Clean dark UI (`#18181B`) that stays visible above active windows without title-bar clutter.
- **Draggable & Edge-Snapping:** Drag anywhere on the clock to reposition it; hold `Shift` while dragging to snap cleanly to screen edges.
- **Smooth Edge & Corner Resizing:** Resize from any edge or corner with dynamic font scaling for both time and date.
- **Alarms & Reminders:** Add, toggle, or delete multiple alarms using 24-hour (`18:50`) or 12-hour (`6:50 PM`) formats, complete with custom notes, 5-minute snooze, and dismiss alerts.
- **Custom or Default Alarm Audio:** Select any `.wav` file from the right-click menu or fall back automatically to the Windows default notification sound.
- **Customizable Display:** Switch between 12-hour and 24-hour formats, toggle seconds on or off, and adjust window opacity (`100%`, `85%`, `60%`).
- **Persistent Settings:** Automatically saves window coordinates, dimensions, display preferences, selected audio path, and alarms to `%APPDATA%\FloatingClock\clock_config.json`.

## Requirements MinimalistClock.exe

- Windows (uses `winsound` for audio playback; falls back to system bell on other platforms)
- Python 3.8+ (uses only standard library modules: `tkinter`, `json`, `datetime`, `os`, `sys`, `winsound`)

  
## Note 
- For users without Python use MinimalistClock.exe, I haven't tested it on a system without python but it should work.

## Usage

Run the script directly without opening a console window:

```bash
pythonw clock_with_alarm.pyw
