# Requirements (owner's requests, in order)

| # | Request | Decision taken |
|---|---|---|
| 1 | Calendar widget like the iPhone / Ubuntu calendar, can float in front of other windows | GTK app with keep-on-top |
| 2 | iPhone black theme; year, month, week views; warning that days are passing | Past days dimmed, red "days left" countdown |
| 3 | 75% size, start at login, Monday-first weeks, open on Month | Done as asked |
| 4 | No scrolling needed in Year, Month and Week | Window height fits the content; see 03 |
| 5 | One repo, `main` as production master, one branch per platform | 4 platform folders and branches |
| 6 | MacBook-style close and hide, premium look | Red closes, yellow hides to dock / taskbar |
| 7 | Daily task manager, app still opens on the calendar | Bottom bar switches sections |
| 8 | Tasks: optional time (red when passed and not done), priority, carry over only by choice | Never moved automatically |
| 9 | Data survives closing the app; auto-save everything | Saved on every change, including drafts |
| 10 | "My Notes" like iPhone (iOS 18) Notes | Pinned, search, date groups, checklists, Recently Deleted |
| 11 | Easy connection to Claude, tied to one Gmail, data in all apps | Events: Google Calendar. Tasks and notes: own Cloudflare service. Claude can read, add and update, never permanently delete |
| 12 | Server is optional; by default data stays on the device | Nothing is sent before "Connect" |

The owner has said more features will follow. Do not start them until asked.
