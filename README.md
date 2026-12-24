# Calendar Widget

Dark iPhone-style calendar: **Year / Month / Week** tabs, Monday-first weeks, past days dimmed, red
"days left" countdown (year / month / week), events per day. Opens on Month.

| Folder | Platform | Tech | Status |
|---|---|---|---|
| 1-linux | Ubuntu desktop | Python + GTK3 | Built, running |
| 2-windows | Windows .exe | Electron + web UI (www/) | Source only, not built here |
| 3-android | Android .apk | Capacitor + web UI (www/) | Source only, not built here |
| 4-ios | iPhone/iPad | Capacitor + web UI (www/) | Source only, needs a Mac + Xcode |

- Folders 2, 3, 4 share the same `www/` (HTML/CSS/JS). It is identical in all three; change it in one, copy to the others.
- Phones get a full-screen app, not a home-screen widget (those need separate native code).
- Events are stored on each device. They are not synced between devices.
