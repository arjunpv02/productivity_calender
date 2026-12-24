#!/usr/bin/python3
"""Desktop calendar widget (GTK3) - iPhone dark-mode style.
Tabs: Year / Month / Week. Past days dimmed, red countdown of days left."""
import calendar
import datetime as dt
import json
import os
import re

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

CONF_DIR = os.path.expanduser("~/.config/calendar-widget")
EVENTS_FILE = os.path.join(CONF_DIR, "events.json")
STATE_FILE = os.path.join(CONF_DIR, "state.json")
SCALE = 0.75
EV_LIST_H = 60  # px of Month event list before it scrolls
W, H = int(430 * SCALE), int(760 * SCALE)

RED = "#FF3B30"
CSS = ("""
* { font-family: Ubuntu, sans-serif; }
window { background: transparent; }
button { min-height: 0; min-width: 0; }
separator { margin: 0; }
#card { background-color: #000000; border-radius: 22px; border: 1px solid #1c1c1e; padding: 14px 16px; }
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
""").replace("RED", RED)
# shrink every size >1px by SCALE (keeps 1px borders, 999px circles)
CSS = re.sub(r"(\d+)px", lambda m: m.group(0) if int(m.group(1)) in (1, 999)
             else f"{max(1, round(int(m.group(1)) * SCALE))}px", CSS).encode()


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def save(path, data):
    os.makedirs(CONF_DIR, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f)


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

        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_size_request(W, -1)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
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
        GLib.timeout_add_seconds(60, self.tick)

    # ---------- window behaviour
    def on_key(self, w, e):
        if e.keyval == Gdk.KEY_Escape:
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
            self.today = dt.date.today()
            self.build()
        return True

    def menu(self, ev):
        m = Gtk.Menu()
        it = Gtk.CheckMenuItem(label="Keep on top")
        it.set_active(self.state.get("pinned", True))
        it.connect("toggled", lambda *_: self.toggle_pin())
        m.append(it)
        for label, fn in (("Go to today", self.go_today), ("Quit", self.destroy)):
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
        self.card.pack_start(self.countdown(), False, False, 0)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        {"Year": self.year_view, "Month": self.month_view, "Week": self.week_view}[self.tab](body)
        self.card.pack_start(body, True, True, 0)
        self.card.show_all()

    def fit_height(self):
        """Fixed shape: height of the tallest tab, so no tab ever needs a scroll."""
        cur, tallest = self.tab, 0
        for t in ("Year", "Month", "Week"):
            self.tab = t
            self.build()
            tallest = max(tallest, self.card.get_preferred_height_for_width(W)[1])
        self.tab = cur
        self.build()
        self.set_size_request(W, tallest)
        self.resize(W, tallest)
        return tallest

    def top_bar(self):
        bar = Gtk.Box(spacing=6)
        seg = css(Gtk.Box(spacing=0), "seg")
        for t in ("Year", "Month", "Week"):
            b = css(Gtk.Button(label=t), "active" if t == self.tab else None)
            b.connect("clicked", lambda _b, t=t: self.set_tab(t))
            seg.pack_start(b, False, False, 0)
        bar.pack_start(seg, False, False, 0)

        close = css(Gtk.Button(label="✕"), "flat", "off")
        close.connect("clicked", lambda *_: self.destroy())
        pin = css(Gtk.Button(label="📌"), "flat", None if self.state.get("pinned", True) else "off")
        pin.set_tooltip_text("Keep on top")
        pin.connect("clicked", lambda *_: self.toggle_pin())
        today = css(Gtk.Button(label="Today"), "flat")
        today.connect("clicked", lambda *_: self.go_today())
        for w in (close, pin, today):
            bar.pack_end(w, False, False, 0)
        return bar

    def countdown(self):
        t = self.today
        box = css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6), "cdbox")
        ydays = 366 if calendar.isleap(t.year) else 365
        doy = t.timetuple().tm_yday
        mdays = calendar.monthrange(t.year, t.month)[1]
        wpos = (t - week_start(t)).days + 1
        rows = [
            (f"{ydays - doy} days left in {t.year}", f"Day {doy} of {ydays}", doy / ydays),
            (f"{mdays - t.day} days left in {t:%B}", f"Day {t.day} of {mdays}", t.day / mdays),
            (f"{7 - wpos} days left this week", f"Day {wpos} of 7", wpos / 7),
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
            body.pack_start(ent, False, False, 0)

    # ---------- events
    def add_event(self, d, text):
        text = text.strip()
        if text:
            self.events.setdefault(d.isoformat(), []).append(text)
            save(EVENTS_FILE, self.events)
            self.build()

    def del_event(self, d, i):
        k = d.isoformat()
        self.events[k].pop(i)
        if not self.events[k]:
            del self.events[k]
        save(EVENTS_FILE, self.events)
        self.build()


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
    import sys
    CalendarApp().run(sys.argv)
