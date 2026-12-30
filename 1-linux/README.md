# Linux (Ubuntu)
Run: `/usr/bin/python3 calendar_widget.py` (needs system Python with GTK3 / `python3-gi`).
- Single instance, keep-on-top (📌), drag to move, right-click menu, Esc quits.
- App menu entry: copy `calendar-widget.desktop` to `~/.local/share/applications/`.
- Start at login: copy it to `~/.config/autostart/`.
- Data: `~/.config/calendar-widget/`.

## Controls and tasks
- Red button closes, yellow button hides to the dock.
- **Calendar | Tasks** bar at the bottom. Opens on Calendar.
- Tasks: per day, optional time (24-hour), High / Medium / Low priority. Red when the time has passed and it is not done.
- Unfinished tasks are never moved automatically: use ↪ on a task, or **Carry all**.
- **Notes** (bottom bar): pinned, search, date groups, checklists, Recently Deleted (30 days).
- Everything is saved as you type, including half-typed tasks and events.
- **☁ Server** (optional): data stays on this device until you connect. Setup: `0-service/README.md` on `main`.
