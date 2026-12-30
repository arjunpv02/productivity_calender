# Windows
Needs Node.js 18+ on Windows.
```
npm install
npm start          # run the widget
npm run dist       # builds dist/Calendar Widget *.exe (portable)
```
- Frameless, always-on-top (📌 toggles), drag to move, Esc / red button quits, single instance.
- Starts at login once installed from the built .exe.
- Build the .exe on Windows (building on Linux needs wine).
- Data: browser storage inside the app's user-data folder.

## Controls and tasks
- Red button closes, yellow button hides to the taskbar.
- **Calendar | Tasks** bar at the bottom. Opens on Calendar.
- Tasks: per day, optional time (24-hour), High / Medium / Low priority. Red when the time has passed and it is not done.
- Unfinished tasks are never moved automatically: use ↪ on a task, or **Carry all**.
- **Notes** (bottom bar): pinned, search, date groups, checklists, Recently Deleted (30 days).
- Everything is saved as you type, including half-typed tasks and events.
- **☁ Server** (optional): data stays on this device until you connect. Setup: `0-service/README.md` on `main`.
