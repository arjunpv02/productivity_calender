# Android (.apk)
Needs: Node.js 18+, JDK 17+, Android Studio (Android SDK).
```
npm install
npx cap add android      # creates the android/ project (once)
npx cap sync android     # run again after changing www/
npx cap open android     # opens Android Studio: Build > Build APK(s)
```
Or from the terminal: `cd android && ./gradlew assembleDebug`
-> `android/app/build/outputs/apk/debug/app-debug.apk`

Install on the phone: copy the .apk over and allow "install unknown apps".
Tip: for the system status-bar to match the black theme, add `@capacitor/status-bar` later if it looks off.

## Controls and tasks
- **Calendar | Tasks** bar at the bottom. Opens on Calendar.
- Tasks: per day, optional time (24-hour), High / Medium / Low priority. Red when the time has passed and it is not done.
- Unfinished tasks are never moved automatically: use ↪ on a task, or **Carry all**.
- **Notes** (bottom bar): pinned, search, date groups, checklists, Recently Deleted (30 days).
- Everything is saved as you type, including half-typed tasks and events.
- **☁ Server** (optional): data stays on this device until you connect. Setup: `0-service/README.md` on `main`.
