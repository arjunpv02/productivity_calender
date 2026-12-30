#!/usr/bin/python3
"""Desktop calendar widget (GTK3) - iPhone dark-mode style.
Calendar (Year / Month / Week) and a daily task manager.
Past days dimmed, red countdown of days left, overdue tasks in red."""
import calendar
import datetime as dt
import json
import os
import re
import shutil
import sys
import threading
import time
import webbrowser

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import cloud  # noqa: E402

CONF_DIR = os.path.expanduser("~/.config/calendar-widget")
EVENTS_FILE = os.path.join(CONF_DIR, "events.json")
STATE_FILE = os.path.join(CONF_DIR, "state.json")
SYNC_FILE = os.path.join(CONF_DIR, "server.json")  # only exists once connected
TASKS_FILE = os.path.join(CONF_DIR, "tasks.json")
NOTES_FILE = os.path.join(CONF_DIR, "notes.json")
KEEP_DELETED = 30 * 86400
BOX, TICK = "○ ", "● "
PRIORITIES = ("High", "Medium", "Low")
SCALE = 0.75
EV_LIST_H = 60  # px of Month event list before it scrolls
W, H = int(430 * SCALE), int(760 * SCALE)

RED = "#FF3B30"
CSS = ("""
* { font-family: Ubuntu, sans-serif; }
window { background: transparent; }
button { min-height: 0; min-width: 0; }
separator { margin: 0; }
#card { background-image: linear-gradient(to bottom, #101014, #000000 35%); background-color: #000000;
        border-radius: 22px; border: 1px solid #2c2c2e; padding: 14px 16px; }
scrolledwindow, viewport { background: transparent; border: none; }
label { color: #ffffff; }

/* top bar */
.seg { background-color: #1c1c1e; border-radius: 9px; padding: 2px; }
.seg button { background: transparent; border: none; box-shadow: none; color: #fff; font-size: 13px;
              border-radius: 7px; padding: 3px 14px; min-height: 0; }
.seg button.active { background-color: #636366; font-weight: bold; }
button.flat { background: transparent; border: none; box-shadow: none; color: RED; padding: 2px 6px; min-height: 0; font-size: 15px; }
button.flat:hover { background-color: #1c1c1e; border-radius: 8px; }
button.flat label { color: RED; }
button.flat.off label { color: #8E8E93; }

/* countdown */
.cd-title { color: #8E8E93; font-size: 13px; font-weight: bold; }
.cd-text { color: #ffffff; font-size: 13px; }
.cd-big { color: RED; font-size: 13px; font-weight: bold; }
progressbar trough { min-height: 4px; background-color: #2c2c2e; border-radius: 2px; border: none; }
progressbar progress { min-height: 4px; background-color: RED; border-radius: 2px; border: none; }
.cdbox { background-color: #1c1c1e; border-radius: 12px; padding: 10px 12px; }

/* titles */
.bigtitle { font-size: 30px; font-weight: bold; color: #fff; }
.bigtitle.red { color: RED; }
.back label { color: RED; font-size: 15px; }

/* year view */
.mini-name { font-size: 14px; font-weight: bold; color: #fff; }
.mini-name.cur { color: RED; }
.mini-day { font-size: 12px; color: #fff; min-width: 15px; min-height: 12px; }
.mini-day.past { color: #48484a; }
.mini-day.wkend { color: #8E8E93; }
.mini-day.today { background-color: RED; color: #fff; border-radius: 999px; font-weight: bold; }
.minibox:hover { background-color: #1c1c1e; border-radius: 10px; }

/* month view */
.dow { color: #8E8E93; font-size: 13px; }
separator { background-color: #2c2c2e; min-height: 1px; }
button.day { background: transparent; border: none; box-shadow: none; padding: 2px 0; min-height: 0; }
button.day .num { font-size: 18px; color: #fff; min-width: 36px; min-height: 36px; border-radius: 999px; }
button.day.wkend .num { color: #8E8E93; }
button.day.past .num { color: #48484a; }
button.day.sel .num { background-color: #ffffff; color: #000; font-weight: bold; }
button.day.today .num { color: RED; font-weight: bold; }
button.day.today.sel .num { background-color: RED; color: #fff; }
.dot { color: #8E8E93; font-size: 9px; margin-top: -4px; }

/* events / week */
.evhead { font-size: 15px; font-weight: bold; color: #fff; }
.evhead.past { color: #636366; }
.ev { font-size: 14px; color: #fff; }
.ev.past { color: #636366; }
.evbar { background-color: RED; min-width: 3px; border-radius: 2px; }
.none { font-size: 13px; color: #636366; }
.wrow { padding: 3px 4px; border-radius: 10px; }
.wrow.sel { background-color: #1c1c1e; }
.wnum { font-size: 19px; font-weight: bold; color: #fff; min-width: 40px; }
.wnum.today { color: RED; }
.wnum.past, .wname.past { color: #48484a; }
.wname { font-size: 12px; color: #8E8E93; }
.wname.today { color: RED; font-weight: bold; }
.tag { color: RED; font-size: 11px; font-weight: bold; }
entry { background-color: #1c1c1e; color: #fff; border: none; border-radius: 10px; min-height: 30px; box-shadow: none; }
button.x { background: transparent; border: none; box-shadow: none; padding: 0 6px; min-height: 0; }
button.x label { color: #636366; }

/* mac style window buttons */
button.light { border: none; box-shadow: none; padding: 0; min-width: 16px; min-height: 16px; border-radius: 999px; }
button.light.close { background: #FF5F57; }
button.light.hide { background: #FEBC2E; }
button.light label { color: transparent; font-size: 11px; font-weight: bold; }
button.light:hover label { color: #4a2a00; }

/* bottom bar */
.tabbar { border-top: 1px solid #2c2c2e; padding-top: 8px; }
.tabbar button { background: transparent; border: none; box-shadow: none; border-radius: 12px; padding: 4px 0; }
.tabbar button label { color: #8E8E93; font-size: 14px; font-weight: bold; }
.tabbar button image { color: #8E8E93; }
.tabbar button.active { background-color: #1c1c1e; }
.tabbar button.active label, .tabbar button.active image { color: RED; }

/* tasks */
.task { background-color: #1c1c1e; border-radius: 12px; padding: 8px 8px; border: 1px solid #262628; }
.task.over { background-color: #2a0f0e; border-color: #6b1f1a; }
.task.over .ttext, .task.over .tmeta { color: RED; }
.ttext { font-size: 14px; color: #fff; }
.tmeta { font-size: 11px; color: #8E8E93; }
.task.done .ttext { color: #636366; text-decoration-line: line-through; }
button.check { background: transparent; box-shadow: none; border: 1px solid #636366; border-radius: 999px;
               padding: 0; min-width: 22px; min-height: 22px; }
button.check label { color: transparent; font-size: 13px; font-weight: bold; }
button.check.on { background-color: #30D158; border-color: #30D158; }
button.check.on label { color: #000; }
button.pri { background: transparent; border: none; box-shadow: none; padding: 0 4px; }
button.pri label { font-size: 12px; font-weight: bold; }
.p0 label, label.p0 { color: RED; }
.p1 label, label.p1 { color: #FF9F0A; }
.p2 label, label.p2 { color: #0A84FF; }
.addbox button.pri { background-color: #1c1c1e; border-radius: 10px; padding: 0 10px; }
entry.bad { color: RED; }

/* notes (iOS style) */
button.gold { background: transparent; border: none; box-shadow: none; padding: 2px 6px; }
button.gold label { color: #FFD60A; font-size: 15px; }
.group { background-color: #1c1c1e; border-radius: 12px; }
button.note { background: transparent; border: none; box-shadow: none; border-radius: 12px; padding: 7px 12px; }
button.note:hover { background-color: #2c2c2e; }
.ntitle { font-size: 14px; font-weight: bold; color: #fff; }
.nsub { font-size: 12px; color: #8E8E93; }
.nhead { font-size: 18px; font-weight: bold; color: #fff; }
checkbutton label { font-size: 12px; }
textview, textview text { background-color: #000000; color: #ffffff; font-size: 15px; caret-color: #FFD60A; }
""").replace("RED", RED)
# shrink every size >1px by SCALE (keeps 1px borders, 999px circles)
CSS = re.sub(r"(\d+)px", lambda m: m.group(0) if int(m.group(1)) in (1, 999)
             else f"{max(1, round(int(m.group(1)) * SCALE))}px", CSS).encode()


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception:  # damaged file: keep a copy before anything overwrites it
        os.replace(path, f"{path}.damaged-{int(time.time())}")
        return default


def save(path, data):
    os.makedirs(CONF_DIR, exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(path + ".tmp", path)  # a crash mid-write never loses the old file


def css(widget, *classes):
    ctx = widget.get_style_context()
    for c in classes:
        if c:
            ctx.add_class(c)
    return widget


def lbl(text, *classes, xalign=0.5):
    return css(Gtk.Label(label=text, xalign=xalign), *classes)


def week_start(d):  # Monday-start weeks
    return d - dt.timedelta(days=d.weekday())


class CalendarWidget(Gtk.Window):
    def __init__(self, app=None):
        super().__init__(title="Calendar", application=app)
        self.events = load(EVENTS_FILE, {})
        self.state = load(STATE_FILE, {"pinned": True})
        self.today = dt.date.today()
        self.sel = self.today
        self.year = self.today.year
        self.month = self.today.replace(day=1)
        self.week = week_start(self.today)
        self.tab = "Month"  # always open on Month
        self.section = "Calendar"  # always open on Calendar
        self.tasks = load(TASKS_FILE, {})
        self.task_day = self.today
        self.draft, self.draft_time, self.draft_pri = self.state.get("task_draft", ["", "", 1])
        self.event_drafts = self.state.get("event_drafts", {})
        old = time.time() - KEEP_DELETED
        self.notes = [n for n in load(NOTES_FILE, []) if not n["deleted"] or n["deleted"] > old]
        self.note, self.query, self.show_deleted = None, "", False
        self.server = load(SYNC_FILE, None) or cloud.new_state()
        self.busy, self.server_msg, self.server_url, self.upload = False, "", self.server["url"], True

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_size_request(W, -1)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(False)  # hidden window stays in the dock
        self.set_icon_name("x-office-calendar")
        self.set_keep_above(self.state.get("pinned", True))
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.card.set_name("card")
        self.add(self.card)

        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("button-press-event", self.on_press)
        self.connect("key-press-event", self.on_key)
        self.connect("configure-event", self.on_moved)

        self.build()
        self.show_all()
        self.fit_height()
        self.move(*self.state.get("pos", [40, 40]))
        GLib.timeout_add_seconds(20, self.tick)
        GLib.timeout_add_seconds(30, self.sync)
        GLib.idle_add(lambda: self.sync() and False)
        self.overdue_seen = self.overdue_ids()

    # ---------- window behaviour
    def on_key(self, w, e):
        if e.keyval == Gdk.KEY_Escape:
            if self.section == "Notes" and self.note:
                self.close_note()
            else:
                self.destroy()

    def on_press(self, w, ev):
        if ev.button == 1:
            self.begin_move_drag(ev.button, int(ev.x_root), int(ev.y_root), ev.time)
        elif ev.button == 3:
            self.menu(ev)
        return False

    def on_moved(self, w, ev):
        self.state["pos"] = [ev.x, ev.y]
        if getattr(self, "_save_id", None):
            GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(500, self.persist)

    def persist(self):
        self._save_id = None
        save(STATE_FILE, self.state)
        return False

    def tick(self):
        if dt.date.today() != self.today:
            if self.task_day == self.today:
                self.task_day = dt.date.today()
            self.today = dt.date.today()
            self.build()
        elif self.section == "Tasks" and self.overdue_ids() != self.overdue_seen:
            self.build()  # a task just passed its time
        self.overdue_seen = self.overdue_ids()
        return True

    def menu(self, ev):
        m = Gtk.Menu()
        it = Gtk.CheckMenuItem(label="Keep on top")
        it.set_active(self.state.get("pinned", True))
        it.connect("toggled", lambda *_: self.toggle_pin())
        m.append(it)
        for label, fn in (("Go to today", self.go_today), ("Server…", lambda: self.set_section("Server")), ("Hide", self.iconify), ("Quit", self.destroy)):
            mi = Gtk.MenuItem(label=label)
            mi.connect("activate", lambda *_a, fn=fn: fn())
            m.append(mi)
        m.show_all()
        m.popup_at_pointer(ev)

    def toggle_pin(self):
        self.state["pinned"] = not self.state.get("pinned", True)
        self.set_keep_above(self.state["pinned"])
        self.persist()
        self.build()

    def go_today(self):
        self.sel = self.today
        self.year = self.today.year
        self.month = self.today.replace(day=1)
        self.week = week_start(self.today)
        self.task_day = self.today
        self.build()

    def set_tab(self, tab):
        self.tab = tab
        self.state["tab"] = tab
        self.persist()
        self.build()

    def open_month(self, y, m):
        self.month = dt.date(y, m, 1)
        self.set_tab("Month")

    def select(self, d):
        self.sel = d
        self.month = d.replace(day=1)
        self.build()

    def shift(self, n):
        if self.tab == "Year":
            self.year += n
        elif self.tab == "Month":
            y, m = self.month.year, self.month.month + n
            y += (m - 1) // 12
            self.month = dt.date(y, (m - 1) % 12 + 1, 1)
        else:
            self.week += dt.timedelta(days=7 * n)
            self.sel += dt.timedelta(days=7 * n)  # keep a day selected in the shown week
        self.build()

    # ---------- build
    def build(self):
        for c in self.card.get_children():
            self.card.remove(c)
        self.card.pack_start(self.top_bar(), False, False, 0)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        if self.section == "Calendar":
            self.card.pack_start(self.countdown(), False, False, 0)
            {"Year": self.year_view, "Month": self.month_view, "Week": self.week_view}[self.tab](body)
        else:
            body.set_spacing(8)
            {"Tasks": self.tasks_view, "Notes": self.notes_view, "Server": self.server_view}[self.section](body)
        self.card.pack_start(body, True, True, 0)
        self.card.pack_end(self.tab_bar(), False, False, 0)
        self.card.show_all()

    def fit_height(self):
        """Fixed shape: height of the tallest tab, so no tab ever needs a scroll."""
        cur, tallest = self.tab, 0
        section, self.section = self.section, "Calendar"
        for t in ("Year", "Month", "Week"):
            self.tab = t
            self.build()
            tallest = max(tallest, self.card.get_preferred_height_for_width(W)[1])
        self.tab, self.section = cur, section
        self.build()
        self.set_size_request(W, tallest)
        self.resize(W, tallest)
        return tallest

    def top_bar(self):
        bar = Gtk.Box(spacing=6)
        for kind, sign, tip, fn in (("close", "×", "Close", self.destroy), ("hide", "–", "Hide to dock", self.iconify)):
            btn = css(Gtk.Button(label=sign), "light", kind)
            btn.set_valign(Gtk.Align.CENTER)
            btn.set_tooltip_text(tip)
            btn.connect("clicked", lambda _b, fn=fn: fn())
            bar.pack_start(btn, False, False, 0)
        if self.section == "Calendar":
            seg = css(Gtk.Box(spacing=0), "seg")
            for t in ("Year", "Month", "Week"):
                b = css(Gtk.Button(label=t), "active" if t == self.tab else None)
                b.connect("clicked", lambda _b, t=t: self.set_tab(t))
                seg.pack_start(b, False, False, 0)
            seg.set_margin_start(6)
            bar.pack_start(seg, False, False, 0)
        pin = css(Gtk.Button(label="📌"), "flat", None if self.state.get("pinned", True) else "off")
        pin.set_tooltip_text("Keep on top")
        pin.connect("clicked", lambda *_: self.toggle_pin())
        today = css(Gtk.Button(label="Today"), "flat")
        today.connect("clicked", lambda *_: self.go_today())
        cloud_btn = css(Gtk.Button(label="☁"), "flat", None if self.server["token"] else "off")
        cloud_btn.set_tooltip_text("Connected to server" if self.server["token"] else "Local only")
        cloud_btn.connect("clicked", lambda *_: self.set_section("Server"))
        for w in (pin, cloud_btn) if self.section in ("Notes", "Server") else (pin, cloud_btn, today):
            bar.pack_end(w, False, False, 0)
        return bar

    def tab_bar(self):
        bar = css(Gtk.Box(spacing=8, homogeneous=True), "tabbar")
        for name, icon in (("Calendar", "x-office-calendar-symbolic"), ("Tasks", "object-select-symbolic"),
                           ("Notes", "accessories-text-editor-symbolic")):
            b = css(Gtk.Button(), "active" if name == self.section else None)
            h = Gtk.Box(spacing=6)
            h.set_halign(Gtk.Align.CENTER)
            h.pack_start(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU), False, False, 0)
            h.pack_start(Gtk.Label(label=name), False, False, 0)
            b.add(h)
            b.connect("clicked", lambda _b, name=name: self.set_section(name))
            b.set_tooltip_text("My Notes" if name == "Notes" else name)
            bar.pack_start(b, True, True, 0)
        return bar

    def set_section(self, name):
        self.drop_empty_note()
        self.note, self.show_deleted = None, False
        self.section = name
        self.build()

    # ---------- Tasks
    def is_overdue(self, day, task):
        if task["done"]:
            return False
        if day < self.today:
            return True
        return day == self.today and bool(task["time"]) and task["time"] < dt.datetime.now().strftime("%H:%M")

    def overdue_ids(self):
        d = self.task_day
        return [i for i, t in enumerate(self.tasks.get(d.isoformat(), [])) if self.is_overdue(d, t)]

    def earlier_open(self):
        return [(k, t) for k, ts in sorted(self.tasks.items()) if k < self.today.isoformat()
                for t in ts if not t["done"]]

    def tasks_view(self, body):
        d = self.task_day
        tasks = self.tasks.get(d.isoformat(), [])
        title = "Today" if d == self.today else f"{d:%a, %b %-d}"
        row = Gtk.Box(spacing=4)
        row.pack_start(lbl(title, "bigtitle", "red" if d == self.today else None, xalign=0), True, True, 0)
        for s_, n in (("›", 1), ("‹", -1)):
            b = css(Gtk.Button(label=s_), "flat")
            b.connect("clicked", lambda _b, n=n: self.shift_task_day(n))
            row.pack_end(b, False, False, 0)
        body.pack_start(row, False, False, 0)

        done = sum(t["done"] for t in tasks)
        over = sum(self.is_overdue(d, t) for t in tasks)
        summary = css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "cdbox")
        line = Gtk.Box()
        line.pack_start(lbl(f"{done} of {len(tasks)} done", "cd-text", xalign=0), True, True, 0)
        if over:
            line.pack_end(lbl(f"{over} overdue", "cd-big", xalign=1), False, False, 0)
        summary.pack_start(line, False, False, 0)
        pb = Gtk.ProgressBar()
        pb.set_fraction(done / len(tasks) if tasks else 0)
        summary.pack_start(pb, False, False, 0)
        body.pack_start(summary, False, False, 0)

        earlier = self.earlier_open()
        if d == self.today and earlier:
            carry = Gtk.Box(spacing=6)
            see = css(Gtk.Button(label=f"{len(earlier)} unfinished from earlier days"), "flat")
            see.set_tooltip_text("Show the oldest day")
            see.connect("clicked", lambda *_: self.shift_task_day((dt.date.fromisoformat(earlier[0][0]) - d).days))
            allb = css(Gtk.Button(label="Carry all"), "flat")
            allb.connect("clicked", lambda *_: self.carry_all())
            carry.pack_start(see, False, False, 0)
            carry.pack_end(allb, False, False, 0)
            body.pack_start(carry, False, False, 0)

        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        order = sorted(enumerate(tasks), key=lambda p: (p[1]["done"], p[1]["pri"], p[1]["time"] or "99:99"))
        for i, t in order:
            lst.pack_start(self.task_row(d, i, t), False, False, 0)
        if not tasks:
            lst.pack_start(lbl("No tasks for this day", "none"), False, False, 20)
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(lst)
        body.pack_start(sw, True, True, 0)

        add = css(Gtk.Box(spacing=6), "addbox")
        ent = Gtk.Entry(width_chars=8)
        ent.set_placeholder_text("New task + Enter")
        ent.set_text(self.draft)
        tm = Gtk.Entry(width_chars=6, max_width_chars=6, max_length=5)
        tm.set_placeholder_text("Time")
        tm.set_tooltip_text("Optional, 24-hour HH:MM")
        tm.set_text(self.draft_time)
        pr = css(Gtk.Button(label=PRIORITIES[self.draft_pri]), "pri", f"p{self.draft_pri}")
        pr.set_tooltip_text("Priority (click to change)")
        ent.connect("changed", lambda e: (setattr(self, "draft", e.get_text()), self.save_draft()))
        tm.connect("changed", lambda e: (setattr(self, "draft_time", e.get_text()), self.save_draft(),
                                         e.get_style_context().remove_class("bad")))
        pr.connect("clicked", lambda b: self.cycle_draft_pri(b))
        for w in (ent, tm):
            w.connect("activate", lambda _w, tm=tm: self.add_task(tm))
        add.pack_start(ent, True, True, 0)
        add.pack_start(tm, False, False, 0)
        add.pack_start(pr, False, False, 0)
        body.pack_start(add, False, False, 0)

    def task_row(self, d, i, t):
        over = self.is_overdue(d, t)
        row = css(Gtk.Box(spacing=8), "task", "done" if t["done"] else None, "over" if over else None)
        chk = css(Gtk.Button(label="✓"), "check", "on" if t["done"] else None)
        chk.set_valign(Gtk.Align.CENTER)
        chk.connect("clicked", lambda *_: self.toggle_task(d, i))
        row.pack_start(chk, False, False, 0)
        mid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        text = lbl(t["text"], "ttext", xalign=0)
        text.set_line_wrap(True)
        text.set_line_wrap_mode(2)  # WORD_CHAR
        text.set_max_width_chars(12)
        mid.pack_start(text, False, False, 0)
        meta = [t["time"]] if t["time"] else []
        if over:
            meta.append("Overdue")
        if meta:
            mid.pack_start(lbl(" · ".join(meta), "tmeta", xalign=0), False, False, 0)
        row.pack_start(mid, True, True, 0)
        x = css(Gtk.Button(label="✕"), "x")
        x.connect("clicked", lambda *_: self.del_task(d, i))
        row.pack_end(x, False, False, 0)
        if not t["done"]:
            nxt = self.today if d < self.today else d + dt.timedelta(days=1)
            mv = css(Gtk.Button(label="↪"), "flat")
            mv.set_tooltip_text("Carry to today" if d < self.today else "Carry to next day")
            mv.connect("clicked", lambda *_: self.carry(d, i, nxt))
            row.pack_end(mv, False, False, 0)
        pr = css(Gtk.Button(label=PRIORITIES[t["pri"]][0]), "pri", f"p{t['pri']}")
        pr.set_tooltip_text(f"{PRIORITIES[t['pri']]} priority (click to change)")
        pr.connect("clicked", lambda *_: self.cycle_task_pri(d, i))
        row.pack_end(pr, False, False, 0)
        return row

    def shift_task_day(self, n):
        self.task_day += dt.timedelta(days=n)
        self.build()

    def cycle_draft_pri(self, button):
        ctx = button.get_style_context()
        ctx.remove_class(f"p{self.draft_pri}")
        self.draft_pri = (self.draft_pri + 1) % 3
        ctx.add_class(f"p{self.draft_pri}")
        button.set_label(PRIORITIES[self.draft_pri])
        self.save_draft()

    def add_task(self, time_entry):
        text, raw = self.draft.strip(), self.draft_time.strip()
        if not text:
            return
        when = ""
        if raw:
            m = re.fullmatch(r"([01]?\d|2[0-3])[:.]?([0-5]\d)", raw)
            if not m:
                css(time_entry, "bad")  # keep the draft so the time can be fixed
                return
            when = f"{int(m[1]):02d}:{m[2]}"
        self.tasks.setdefault(self.task_day.isoformat(), []).append(
            {"text": text, "time": when, "pri": self.draft_pri, "done": False})
        self.draft, self.draft_time, self.draft_pri = "", "", 1
        self.save_draft()
        self.save_tasks()

    def toggle_task(self, d, i):
        t = self.tasks[d.isoformat()][i]
        t["done"] = not t["done"]
        self.save_tasks()

    def cycle_task_pri(self, d, i):
        t = self.tasks[d.isoformat()][i]
        t["pri"] = (t["pri"] + 1) % 3
        self.save_tasks()

    def del_task(self, d, i):
        self.tasks[d.isoformat()].pop(i)
        self.save_tasks()

    def move_task(self, d, i, to):
        t = self.tasks[d.isoformat()].pop(i)
        self.tasks.setdefault(to.isoformat(), []).append(t)

    def carry(self, d, i, to):
        self.move_task(d, i, to)
        self.save_tasks()

    def carry_all(self):
        for k in [k for k in self.tasks if k < self.today.isoformat()]:
            for i in reversed(range(len(self.tasks[k]))):
                if not self.tasks[k][i]["done"]:
                    self.move_task(dt.date.fromisoformat(k), i, self.today)
        self.save_tasks()

    def save_tasks(self):
        self.tasks = {k: v for k, v in self.tasks.items() if v}
        save(TASKS_FILE, self.tasks)
        self.changed()
        self.overdue_seen = self.overdue_ids()
        self.build()

    def countdown(self):
        t = self.today
        box = css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "cdbox")
        ydays = 366 if calendar.isleap(t.year) else 365
        doy = t.timetuple().tm_yday
        mdays = calendar.monthrange(t.year, t.month)[1]
        wpos = (t - week_start(t)).days + 1
        left = lambda n: f"{n} day{'' if n == 1 else 's'} left"
        rows = [
            (f"{left(ydays - doy)} in {t.year}", f"Day {doy} of {ydays}", doy / ydays),
            (f"{left(mdays - t.day)} in {t:%B}", f"Day {t.day} of {mdays}", t.day / mdays),
            (f"{left(7 - wpos)} this week", f"Day {wpos} of 7", wpos / 7),
        ]
        for big, small, frac in rows:
            line = Gtk.Box(spacing=6)
            line.pack_start(lbl(big, "cd-big", xalign=0), True, True, 0)
            line.pack_end(lbl(f"{small} · {round(frac * 100)}% gone", "cd-title", xalign=1), False, False, 0)
            pb = Gtk.ProgressBar()
            pb.set_fraction(frac)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            v.pack_start(line, False, False, 0)
            v.pack_start(pb, False, False, 0)
            box.pack_start(v, False, False, 0)
        return box

    def nav(self, title, red=False, back=None):
        row = Gtk.Box(spacing=4)
        if back:
            b = css(Gtk.Button(label="‹ " + back[0]), "flat", "back")
            b.connect("clicked", lambda *_: back[1]())
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            v.pack_start(b, False, False, 0)
            b.set_halign(Gtk.Align.START)
            v.pack_start(lbl(title, "bigtitle", "red" if red else None, xalign=0), False, False, 0)
            row.pack_start(v, True, True, 0)
        else:
            row.pack_start(lbl(title, "bigtitle", "red" if red else None, xalign=0), True, True, 0)
        arrows = Gtk.Box()
        for s, n in (("‹", -1), ("›", 1)):
            b = css(Gtk.Button(label=s), "flat")
            b.connect("clicked", lambda _b, n=n: self.shift(n))
            arrows.pack_start(b, False, False, 0)
        arrows.set_valign(Gtk.Align.END)
        row.pack_end(arrows, False, False, 0)
        return row

    # ---------- Year
    def year_view(self, body):
        body.pack_start(self.nav(str(self.year), red=self.year == self.today.year), False, False, 0)
        grid = Gtk.Grid(column_homogeneous=True, row_spacing=6, column_spacing=8)
        cal = calendar.Calendar(firstweekday=0)
        for m in range(1, 13):
            box = css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3), "minibox")
            cur = (self.year, m) == (self.today.year, self.today.month)
            box.pack_start(lbl(calendar.month_abbr[m], "mini-name", "cur" if cur else None, xalign=0),
                           False, False, 0)
            g = Gtk.Grid(column_homogeneous=True)
            for r, week in enumerate(cal.monthdatescalendar(self.year, m)):
                for c, d in enumerate(week):
                    if d.month != m:
                        g.attach(lbl(""), c, r, 1, 1)
                        continue
                    cls = "today" if d == self.today else ("past" if d < self.today else
                                                           ("wkend" if c in (5, 6) else None))
                    g.attach(lbl(str(d.day), "mini-day", cls), c, r, 1, 1)
            box.pack_start(g, False, False, 0)
            eb = Gtk.EventBox()
            eb.add(box)
            eb.connect("button-press-event", lambda _w, e, m=m: self.open_month(self.year, m) or True)
            grid.attach(eb, (m - 1) % 3, (m - 1) // 3, 1, 1)
        body.pack_start(grid, False, False, 0)

    # ---------- Month
    def month_view(self, body):
        mo = self.month
        is_cur = (mo.year, mo.month) == (self.today.year, self.today.month)
        body.pack_start(self.nav(f"{mo:%B}", red=is_cur,
                                 back=(str(mo.year), lambda: (setattr(self, "year", mo.year),
                                                              self.set_tab("Year")))), False, False, 0)
        hdr = Gtk.Grid(column_homogeneous=True)
        for i, n in enumerate("MTWTFSS"):
            hdr.attach(lbl(n, "dow"), i, 0, 1, 1)
        body.pack_start(hdr, False, False, 0)

        cal = calendar.Calendar(firstweekday=0)
        for week in cal.monthdatescalendar(mo.year, mo.month):
            body.pack_start(Gtk.Separator(), False, False, 0)
            g = Gtk.Grid(column_homogeneous=True)
            for c, d in enumerate(week):
                if d.month != mo.month:
                    g.attach(lbl(""), c, 0, 1, 1)
                    continue
                b = css(Gtk.Button(), "day",
                        "today" if d == self.today else ("past" if d < self.today else None),
                        "wkend" if c in (5, 6) else None,
                        "sel" if d == self.sel else None)
                v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                n = lbl(str(d.day), "num")
                n.set_halign(Gtk.Align.CENTER)
                v.pack_start(n, False, False, 0)
                v.pack_start(lbl("●" if self.events.get(d.isoformat()) else " ", "dot"), False, False, 0)
                b.add(v)
                b.connect("clicked", lambda _b, d=d: self.select(d))
                g.attach(b, c, 0, 1, 1)
            body.pack_start(g, False, False, 0)
        body.pack_start(Gtk.Separator(), False, False, 0)
        self.day_events(body, self.sel, with_entry=True)

    def day_events(self, body, d, with_entry=False):
        past = d < self.today
        title = "Today" if d == self.today else f"{d:%A, %B %-d}"
        body.pack_start(lbl(title, "evhead", "past" if past else None, xalign=0), False, False, 0)
        evs = self.events.get(d.isoformat(), [])
        if not evs:
            body.pack_start(lbl("No Events", "none", xalign=0), False, False, 0)
        # event list grows up to ~3 rows, then scrolls inside itself (window size stays fixed)
        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for i, text in enumerate(evs):
            row = Gtk.Box(spacing=8)
            row.pack_start(css(Gtk.Box(), "evbar"), False, False, 0)
            row.pack_start(lbl(text, "ev", "past" if past else None, xalign=0), True, True, 0)
            x = css(Gtk.Button(label="✕"), "x")
            x.connect("clicked", lambda _b, d=d, i=i: self.del_event(d, i))
            row.pack_end(x, False, False, 0)
            lst.pack_start(row, False, False, 0)
        if evs:
            sw = Gtk.ScrolledWindow()
            sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            sw.set_propagate_natural_height(True)
            sw.set_max_content_height(EV_LIST_H)
            sw.add(lst)
            body.pack_start(sw, False, False, 0)
        if with_entry:
            ent = Gtk.Entry()
            ent.set_placeholder_text(f"Add event on {d:%b %-d} + Enter")
            ent.connect("activate", lambda e, d=d: self.add_event(d, e.get_text()))
            self.keep_draft(ent, d)
            body.pack_start(ent, False, False, 0)

    # ---------- Week
    def week_view(self, body):
        ws = self.week
        we = ws + dt.timedelta(days=6)
        title = f"{ws:%b %-d} – {we:%-d}" if ws.month == we.month else f"{ws:%b %-d} – {we:%b %-d}"
        body.pack_start(self.nav(title, red=ws <= self.today <= we,
                                 back=(f"{ws:%B}", lambda: self.open_month(ws.year, ws.month))),
                        False, False, 0)
        for i in range(7):
            d = ws + dt.timedelta(days=i)
            state = "today" if d == self.today else ("past" if d < self.today else None)
            row = css(Gtk.Box(spacing=10), "wrow", "sel" if d == self.sel else None)
            left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            left.pack_start(lbl(f"{d:%a}".upper(), "wname", state), False, False, 0)
            left.pack_start(lbl(str(d.day), "wnum", state), False, False, 0)
            row.pack_start(left, False, False, 0)
            right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            right.set_valign(Gtk.Align.CENTER)
            if d == self.today:
                right.pack_start(lbl("TODAY", "tag", xalign=0), False, False, 0)
            evs = self.events.get(d.isoformat(), [])
            if not evs:
                right.pack_start(lbl("No Events", "none", xalign=0), False, False, 0)
            else:  # one line per day keeps the week a fixed height
                r = Gtk.Box(spacing=8)
                r.pack_start(css(Gtk.Box(), "evbar"), False, False, 0)
                first = lbl(evs[0], "ev", "past" if d < self.today else None, xalign=0)
                first.set_ellipsize(3)  # Pango.EllipsizeMode.END
                r.pack_start(first, True, True, 0)
                if len(evs) > 1:
                    r.pack_end(lbl(f"+{len(evs) - 1} more", "tag"), False, False, 0)
                right.pack_start(r, False, False, 0)
            row.pack_start(right, True, True, 0)
            eb = Gtk.EventBox()
            eb.add(row)
            eb.connect("button-press-event", lambda _w, e, d=d: (setattr(self, "sel", d), self.build()) and True)
            body.pack_start(eb, False, False, 0)
            body.pack_start(Gtk.Separator(), False, False, 0)
        if ws <= self.sel <= we:
            ent = Gtk.Entry()
            ent.set_placeholder_text(f"Add event on {self.sel:%a %b %-d} + Enter")
            ent.connect("activate", lambda e: self.add_event(self.sel, e.get_text()))
            self.keep_draft(ent, self.sel)
            body.pack_start(ent, False, False, 0)

    # ---------- events
    def add_event(self, d, text):
        text = text.strip()
        if text:
            self.events.setdefault(d.isoformat(), []).append(text)
            self.event_drafts.pop(d.isoformat(), None)
            save(STATE_FILE, self.state)
            save(EVENTS_FILE, self.events)
            self.changed()
            self.build()

    def del_event(self, d, i):
        k = d.isoformat()
        self.events[k].pop(i)
        if not self.events[k]:
            del self.events[k]
        save(EVENTS_FILE, self.events)
        self.changed()
        self.build()


    # ---------- optional server
    def save_server(self):
        save(SYNC_FILE, self.server)
        os.chmod(SYNC_FILE, 0o600)

    def changed(self):
        if not self.server["token"]:
            return
        cloud.track(self.server, self.tasks, self.notes)
        self.save_server()
        if getattr(self, "_push_id", None):
            GLib.source_remove(self._push_id)

        def push():
            self._push_id = None
            self.sync()
            return False
        self._push_id = GLib.timeout_add_seconds(3, push)

    def sync(self):
        if not self.server["token"] or self.busy:
            return True
        self.busy = True
        state = self.server
        sent = cloud.request_body(state, self.events, self.tasks, self.notes)
        sent_events = cloud.pairs(self.events)

        def work():
            try:
                reply, error = cloud.post(state["url"] + "/api/sync", sent, state["token"]), ""
            except Exception as e:
                reply, error = None, str(e)
            GLib.idle_add(done, reply, error)

        def done(reply, error):
            self.busy = False
            if state is not self.server:  # disconnected meanwhile
                return False
            if error == "unauthorized":
                self.server["token"] = ""
                self.server_msg = "Signed out by the server. Connect again."
                self.save_server()
                self.build()
                return False
            before = self.server_msg
            changed = False
            if reply:
                changed = cloud.apply(state, sent, sent_events, reply, self.events, self.tasks, self.notes)
                save(EVENTS_FILE, self.events)
                save(TASKS_FILE, self.tasks)
                save(NOTES_FILE, [n for n in self.notes if n["text"].strip()])
                self.save_server()
                self.server_msg = reply.get("warning") or f"Synced {dt.datetime.now():%H:%M}"
            else:
                self.server_msg = "Offline - will retry"
            editing = self.section == "Notes" and self.note
            typing = self.section == "Server" and not self.server["token"]
            if (changed and not editing) or (self.section == "Server" and not typing and before != self.server_msg):
                self.build()
            return False
        threading.Thread(target=work, daemon=True).start()
        return True

    def connect_server(self, code):
        try:
            url = cloud.clean_url(self.server_url)
        except ValueError as e:
            return self.show_server(str(e))
        self.show_server("Connecting…")

        def work():
            try:
                token, error = cloud.post(url + "/pair/claim", {"code": code})["token"], ""
            except Exception as e:
                token, error = "", str(e)
            GLib.idle_add(done, token, error)

        def done(token, error):
            if not token:
                return self.show_server(error)
            backup = os.path.join(CONF_DIR, f"backup-{int(time.time())}")
            os.makedirs(backup)
            for f in (EVENTS_FILE, TASKS_FILE, NOTES_FILE):
                if os.path.exists(f):
                    shutil.copy2(f, backup)
            self.server = dict(cloud.new_state(), url=url, token=token)
            for n in self.notes:  # a fresh connect forgets an earlier "keep on this device"
                n.pop("local", None)
            for lst in self.tasks.values():
                for t in lst:
                    t.pop("local", None)
            if not self.upload:
                cloud.keep_local(self.server, self.events, self.tasks, self.notes)
                save(TASKS_FILE, self.tasks)
                save(NOTES_FILE, self.notes)
            self.save_server()
            self.server_msg = "Connected"
            self.build()
            self.sync()
            return False
        threading.Thread(target=work, daemon=True).start()

    def show_server(self, msg):
        self.server_msg = msg
        self.build()
        return False

    def disconnect(self):
        url, token = self.server["url"], self.server["token"]

        def bye():
            try:
                cloud.post(url + "/api/disconnect", {}, token)
            except Exception:
                pass
        threading.Thread(target=bye, daemon=True).start()
        self.server = dict(cloud.new_state(), url=url)
        self.save_server()
        self.show_server("Disconnected. Your data stays on this device.")

    def open_sign_in(self):
        try:
            webbrowser.open(cloud.clean_url(self.server_url) + "/pair")
        except ValueError as e:
            self.show_server(str(e))

    def server_view(self, body):
        body.pack_start(lbl("Server", "bigtitle", xalign=0), False, False, 0)

        def text(t, cls="nsub"):
            l = lbl(t, cls, xalign=0)
            l.set_line_wrap(True)
            l.set_max_width_chars(10)
            body.pack_start(l, False, False, 0)

        def button(label, fn):
            b = css(Gtk.Button(label=label), "flat")
            b.connect("clicked", lambda *_: fn())
            body.pack_start(b, False, False, 0)

        if self.server["token"]:
            text("Connected", "nhead")
            text(self.server["url"])
            text(self.server_msg)
            button("Sync now", self.sync)
            button("Disconnect", self.disconnect)
        else:
            text("Local only", "nhead")
            text("Your data stays on this device. Connect only if you want it on other devices and in Claude.")
            url = Gtk.Entry(width_chars=8)
            url.set_placeholder_text("Server address")
            url.set_text(self.server_url)
            url.connect("changed", lambda e: setattr(self, "server_url", e.get_text()))
            body.pack_start(url, False, False, 0)
            button("1. Sign in with Google", self.open_sign_in)
            code = Gtk.Entry(width_chars=8)
            code.set_placeholder_text("2. Code from the sign-in page")
            body.pack_start(code, False, False, 0)
            up = Gtk.CheckButton(label="Upload what is already on this device")
            up.set_active(self.upload)
            up.connect("toggled", lambda c: setattr(self, "upload", c.get_active()))
            body.pack_start(up, False, False, 0)
            code.connect("activate", lambda e: self.connect_server(e.get_text()))
            button("3. Connect", lambda: self.connect_server(code.get_text()))
            text(self.server_msg)

    # ---------- autosave of half-typed entries
    def save_draft(self):
        self.state["task_draft"] = [self.draft, self.draft_time, self.draft_pri]
        save(STATE_FILE, self.state)

    def keep_draft(self, entry, d):
        k = d.isoformat()
        entry.set_text(self.event_drafts.get(k, ""))

        def changed(e):
            if e.get_text():
                self.event_drafts[k] = e.get_text()
            else:
                self.event_drafts.pop(k, None)
            self.state["event_drafts"] = self.event_drafts
            save(STATE_FILE, self.state)
        entry.connect("changed", changed)

    # ---------- My Notes
    def save_notes(self):
        save(NOTES_FILE, [n for n in self.notes if n["text"].strip()])
        self.changed()

    def drop_empty_note(self):
        self.notes = [n for n in self.notes if n["text"].strip()]

    def new_note(self):
        self.note = {"text": "", "pinned": False, "updated": time.time(), "deleted": 0}
        self.notes.append(self.note)
        self.build()

    def open_note(self, note):
        self.note = note
        self.build()

    def close_note(self):
        self.drop_empty_note()
        self.note = None
        self.build()

    def note_action(self, note, **changes):
        note.update(changes)
        self.save_notes()
        self.note = None
        self.build()

    def purge_note(self, note):
        self.notes.remove(note)
        self.save_notes()
        self.note = None
        self.build()

    def note_group(self, n):
        if n["pinned"] and not n["deleted"]:
            return "Pinned"
        d = dt.date.fromtimestamp(n["updated"])
        age = (self.today - d).days
        if age <= 0:
            return "Today"
        if age == 1:
            return "Yesterday"
        if age <= 7:
            return "Previous 7 Days"
        if age <= 30:
            return "Previous 30 Days"
        return f"{d:%B}" if d.year == self.today.year else str(d.year)

    def gold(self, label, fn, tip=None):
        b = css(Gtk.Button(label=label), "gold")
        b.connect("clicked", lambda *_: fn())
        if tip:
            b.set_tooltip_text(tip)
        return b

    def notes_view(self, body):
        if self.note:
            return self.note_editor(body)
        title = "Recently Deleted" if self.show_deleted else "My Notes"
        body.pack_start(lbl(title, "bigtitle", xalign=0), False, False, 0)
        search = Gtk.SearchEntry()
        search.set_placeholder_text("Search")
        search.set_text(self.query)
        body.pack_start(search, False, False, 0)
        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

        def fill(*_):
            self.query = search.get_text()
            for c in lst.get_children():
                lst.remove(c)
            q = self.query.lower()
            found = sorted((n for n in self.notes if bool(n["deleted"]) == self.show_deleted
                            and q in n["text"].lower()),
                           key=lambda n: (n["deleted"] > 0 or not n["pinned"], -n["updated"]))
            group = box = None
            for n in found:
                if self.note_group(n) != group:
                    group = self.note_group(n)
                    lst.pack_start(lbl(group, "nhead", xalign=0), False, False, 0)
                    box = css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "group")
                    lst.pack_start(box, False, False, 0)
                else:
                    box.pack_start(Gtk.Separator(), False, False, 0)
                box.pack_start(self.note_row(n), False, False, 0)
            if not found:
                lst.pack_start(lbl("No Notes", "none"), False, False, 30)
            lst.show_all()

        search.connect("changed", fill)
        fill()
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(lst)
        body.pack_start(sw, True, True, 0)

        foot = Gtk.Box()
        live = sum(not n["deleted"] for n in self.notes)
        gone = len(self.notes) - live

        def flip():
            self.show_deleted = not self.show_deleted
            self.build()
        if self.show_deleted:
            foot.pack_start(self.gold("‹ Notes", flip), False, False, 0)
        else:
            if gone:
                foot.pack_start(self.gold(f"Deleted ({gone})", flip), False, False, 0)
            foot.set_center_widget(lbl(f"{live} Note{'' if live == 1 else 's'}", "nsub"))
            foot.pack_end(self.gold("✎ New", self.new_note, "New note"), False, False, 0)
        body.pack_start(foot, False, False, 0)

    def note_row(self, n):
        lines = [l.strip() for l in n["text"].splitlines() if l.strip()] or ["New Note"]
        d = dt.datetime.fromtimestamp(n["updated"])
        when = f"{d:%H:%M}" if d.date() == self.today else f"{d:%-d/%m/%y}"
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        for text, cls in ((lines[0], "ntitle"),
                          (f"{when}  {lines[1] if len(lines) > 1 else 'No additional text'}", "nsub")):
            l = lbl(text, cls, xalign=0)
            l.set_ellipsize(3)
            l.set_max_width_chars(10)
            v.pack_start(l, False, False, 0)
        b = css(Gtk.Button(), "note")
        b.add(v)
        b.connect("clicked", lambda *_: self.open_note(n))
        return b

    def note_editor(self, body):
        n = self.note
        view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        buf = view.get_buffer()
        buf.set_text(n["text"])
        bold = buf.create_tag("title", weight=700, scale=1.35)

        def style():
            buf.remove_all_tags(*buf.get_bounds())
            end = buf.get_start_iter()
            if not end.ends_line():
                end.forward_to_line_end()
            buf.apply_tag(bold, buf.get_start_iter(), end)

        def changed(*_):  # autosave on every change
            n["text"] = buf.get_text(*buf.get_bounds(), True)
            n["updated"] = time.time()
            style()
            self.save_notes()
        style()
        buf.connect("changed", changed)

        top = Gtk.Box()
        top.pack_start(self.gold("‹ Notes", self.close_note), False, False, 0)
        if n["deleted"]:
            top.pack_end(self.gold("Delete Forever", lambda: self.purge_note(n)), False, False, 0)
            top.pack_end(self.gold("Recover", lambda: self.note_action(n, deleted=0)), False, False, 0)
            view.set_editable(False)
        else:
            top.pack_end(self.gold("Delete", lambda: self.note_action(n, deleted=time.time())), False, False, 0)

            def pin():
                n["pinned"] = not n["pinned"]
                self.save_notes()
                self.build()
            top.pack_end(self.gold("Unpin" if n["pinned"] else "Pin", pin), False, False, 0)
        body.pack_start(top, False, False, 0)

        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(view)
        body.pack_start(sw, True, True, 0)

        def line_start():
            it = buf.get_iter_at_mark(buf.get_insert())
            it.set_line_offset(0)
            return it

        def checklist(tick):
            it = line_start()
            end = it.copy()
            end.forward_chars(2)
            cur = buf.get_text(it, end, True)
            if tick:
                new = {BOX: TICK, TICK: BOX}.get(cur, BOX)
            else:
                new = "" if cur in (BOX, TICK) else BOX
            if cur in (BOX, TICK):
                buf.delete(it, end)
            buf.insert(line_start(), new)
            view.grab_focus()
        if not n["deleted"]:
            foot = Gtk.Box()
            foot.pack_start(self.gold("○ Checklist", lambda: checklist(False)), False, False, 0)
            foot.pack_start(self.gold("● Tick line", lambda: checklist(True)), False, False, 0)
            body.pack_start(foot, False, False, 0)
            GLib.idle_add(view.grab_focus)


class CalendarApp(Gtk.Application):
    """Single instance: launching again just brings the open window to the front."""

    def __init__(self):
        super().__init__(application_id="local.amaldev.CalendarWidget")
        self.win = None

    def do_activate(self):
        if self.win is None:
            self.win = CalendarWidget(self)
        else:
            self.win.present()


if __name__ == "__main__":
    CalendarApp().run(sys.argv)
