# iOS
Needs a Mac with Xcode (iOS apps cannot be built on Linux or Windows) and Node.js 18+.
```
npm install
npx cap add ios          # creates the ios/ project (once)
npx cap sync ios         # run again after changing www/
npx cap open ios         # opens Xcode: pick your device, press Run
```
- A free Apple ID installs it on your own iPhone for 7 days at a time.
- Permanent install / App Store / TestFlight needs the paid Apple Developer account.
- Safe-area (notch) is handled in the CSS.

## Controls and tasks
- **Calendar | Tasks** bar at the bottom. Opens on Calendar.
- Tasks: per day, optional time (24-hour), High / Medium / Low priority. Red when the time has passed and it is not done.
- Unfinished tasks are never moved automatically: use ↪ on a task, or **Carry all**.
- **Notes** (bottom bar): pinned, search, date groups, checklists, Recently Deleted (30 days).
- Everything is saved as you type, including half-typed tasks and events.
- **☁ Server** (optional): data stays on this device until you connect. Setup: `0-service/README.md` on `main`.
