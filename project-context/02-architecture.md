# Architecture

```
 Ubuntu (GTK)   Windows (Electron)   Android / iOS (Capacitor)
      |                |                      |
   local files      local storage inside the app       <- default, works offline
      |                |                      |
      +----------- only after "Connect" ------+
                       |
             0-service (Cloudflare Worker + D1)
               |  tasks, notes        |  events
               |                      v
        Claude connector (/mcp)   Google Calendar  <- Claude's Google connector
```

## Folders
| Folder | Main files |
|---|---|
| `1-linux` | `calendar_widget.py` (whole UI), `cloud.py` (sync), `calendar-widget.desktop` |
| `2-windows` | `main.js`, `preload.js`, `www/` (`app.js`, `cloud.js`, `style.css`, `index.html`) |
| `3-android`, `4-ios` | `www/` (same as Windows), `capacitor.config.json` |
| `0-service` | `src/index.js` (routes), `google.js`, `mcp.js` (Claude tools), `store.js`, `schema.sql` |

- The three `www/` folders must stay identical.
- The UI logic exists twice: Python for Ubuntu, JavaScript for the rest. A feature change needs both.

## Data
| What | Shape | Ubuntu file in `~/.config/calendar-widget/` |
|---|---|---|
| Events | `{ "YYYY-MM-DD": [title] }` | `events.json` |
| Tasks | `{ day: [ {text, time "HH:MM" or "", pri 0=High 1=Medium 2=Low, done} ] }` | `tasks.json` |
| Notes | `[ {text, pinned, updated, deleted} ]` | `notes.json` |
| Window, drafts | | `state.json` |
| Server connection | only exists once connected | `server.json` |

- Note times are in **seconds** on Ubuntu and **milliseconds** in the web app. Web notes also have an `id`.
- The web app uses `localStorage` keys `calendar-widget-events`, `-tasks`, `-notes`, `-drafts`, `-server`.
- Ubuntu writes files atomically (temp file, then replace). A damaged file is renamed, not overwritten.

## Sync
- Each app keeps a "shadow" copy of what the server last agreed, and sends only differences.
- Latest edit wins per item. Deletes are soft.
- Items the user chose not to upload are marked local and stay on the device.
- Claude MCP tools: `list_tasks`, `add_task`, `update_task`, `delete_task`, `list_notes`, `get_note`,
  `add_note`, `update_note`, `trash_note`.
- Known limit: the Google refresh token is stored unencrypted in D1.
