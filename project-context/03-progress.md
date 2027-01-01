# Progress tracker

Update this file with every change.

## Done
- [x] Calendar: Year / Month / Week, dark theme, countdown, events
- [x] Keep-on-top, drag, autostart, close / hide buttons (desktop)
- [x] Daily tasks: time, priority, overdue in red, manual carry over
- [x] My Notes
- [x] Auto-save, including half-typed entries
- [x] Optional server sync and Claude connector (code)
- [x] Ubuntu version running

## Pending (owner's side)
- [ ] Set GitHub default branch to `main` (Settings > General)
- [ ] Deploy `0-service` (steps in `0-service/README.md`)
- [ ] Create the Google OAuth client and choose the Gmail
- [ ] Add the connectors in Claude

## Not tested or not built
- [ ] Windows `.exe` build
- [ ] Android `.apk` build
- [ ] iOS build (needs a Mac)
- [ ] Sync with real Google, Cloudflare and Claude (tested only locally with a fake Google)
- [ ] Bringing the Ubuntu window back from the dock
- [ ] "No scrolling" (requirement 4): the Month event list still scrolls when long; other views not re-checked since Tasks and Notes were added

## Open questions for the owner
- Note folders?
- Reorder tasks by hand, beyond High / Medium / Low?
- Popup reminder for timed tasks?
- Do High / Medium / Low cover "prioritise"?

## History
| Date | Change |
|---|---|
| 2026-12-24 | First versions for Ubuntu, Windows, Android, iOS |
| 2026-12-28 | Four platforms merged into `main` |
| 2026-12-30 | Daily tasks, close / hide buttons; My Notes and auto-save; optional server sync |
| 2027-01-01 | Added `AGENTS.md` and `project-context/` |
