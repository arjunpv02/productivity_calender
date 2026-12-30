"""Optional server sync. Nothing here touches the network until the user connects."""
import json
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter

TASK_KEYS = ("text", "time", "pri", "done")


def now():
    return int(time.time() * 1000)


def new_state():
    return {"url": "", "token": "", "seq": 0, "shadow": {}, "events": [], "local_events": []}


def clean_url(url):
    url = url.strip().rstrip("/")
    if url and "://" not in url:
        url = "https://" + url
    local = url.startswith(("http://localhost", "http://127.0.0.1"))
    if not (url.startswith("https://") or local):
        raise ValueError("Use an https:// server address")
    return url


def post(url, body, token=""):
    req = urllib.request.Request(url, json.dumps(body).encode(), {
        "Content-Type": "application/json", "User-Agent": "calendar-widget",
        **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", "")
        except Exception:
            msg = ""
        raise RuntimeError("unauthorized" if e.code == 401 else msg or f"Server error {e.code}")


def local_items(tasks, notes):
    """{sid: (type, data, the dict in the app)} - assigns ids to new items."""
    out = {}
    for day, lst in tasks.items():
        for t in lst:
            if not t.get("local"):
                t.setdefault("sid", uuid.uuid4().hex)
                out[t["sid"]] = ("task", {"day": day, **{k: t[k] for k in TASK_KEYS}}, t)
    for n in notes:
        if not n.get("local") and n["text"].strip():
            n.setdefault("sid", uuid.uuid4().hex)
            out[n["sid"]] = ("note", {"text": n["text"], "pinned": n["pinned"], "trashed": int(n["deleted"] * 1000),
                                      "edited": int(n["updated"] * 1000)}, n)
    return out


def signature(data):
    return json.dumps(data, sort_keys=True)


def track(state, tasks, notes):
    """Note what changed since the server last agreed, stamped with the time of the edit."""
    shadow, seen = state["shadow"], local_items(tasks, notes)
    for sid, (kind, data, _) in seen.items():
        old = shadow.get(sid)
        if not old or old["deleted"] or old["sig"] != signature(data):
            shadow[sid] = {"type": kind, "data": data, "sig": signature(data), "updated": now(), "deleted": 0, "dirty": 1}
    for sid, old in shadow.items():
        if sid not in seen and not old["deleted"]:
            old.update(deleted=1, dirty=1, updated=now())


def keep_local(state, events, tasks, notes):
    """'Do not upload': what exists now stays on this device only."""
    for lst in tasks.values():
        for t in lst:
            t["local"] = True
    for n in notes:
        n["local"] = True
    state["local_events"] = [[d, t] for d, lst in events.items() for t in lst]


def pairs(events):
    return Counter((d, t) for d, lst in events.items() for t in lst)


def request_body(state, events, tasks, notes):
    track(state, tasks, notes)
    items = [{"id": s, **{k: v[k] for k in ("type", "data", "updated", "deleted")}}
             for s, v in state["shadow"].items() if v["dirty"]]
    have = pairs(events) - Counter(map(tuple, state["local_events"]))
    add, delete = Counter(have), []
    for e in state["events"]:
        key = (e["date"], e["title"])
        if add[key] > 0:
            add[key] -= 1
        else:
            delete.append(e["id"])
    return {"since": state["seq"], "items": items,
            "events": {"add": [{"date": d, "title": t} for d, t in add.elements()], "del": delete}}


def apply(state, sent, sent_events, reply, events, tasks, notes):
    """Merge the server's answer into the app data. Returns True if anything visible changed."""
    track(state, tasks, notes)  # edits made while the request was in flight
    shadow, changed = state["shadow"], False
    for it in sent["items"]:
        s = shadow.get(it["id"])
        if s and s["updated"] == it["updated"]:
            s["dirty"] = 0
    for it in reply["items"]:
        sid, data, mine = it["id"], it["data"], shadow.get(it["id"])
        if mine and mine["dirty"] and mine["updated"] > it["updated"]:
            continue
        current = local_items(tasks, notes).get(sid)
        same = current and not it["deleted"] and signature(current[1]) == signature(data)
        gone = it["deleted"] and not current
        if not (same or gone):
            changed = True
            obj = current[2] if current else {"sid": sid}
            if it["type"] == "task":
                for day in list(tasks):
                    tasks[day] = [t for t in tasks[day] if t is not obj]
                    if not tasks[day]:
                        del tasks[day]
                if not it["deleted"]:
                    obj.update({k: data[k] for k in TASK_KEYS})
                    tasks.setdefault(data["day"], []).append(obj)
            elif it["deleted"]:
                notes[:] = [n for n in notes if n is not obj]
            else:
                obj.update(text=data["text"], pinned=data["pinned"], deleted=data["trashed"] / 1000,
                           updated=data["edited"] / 1000)
                if not current:
                    notes.append(obj)
        shadow[sid] = {"type": it["type"], "data": data, "sig": signature(data), "updated": it["updated"],
                       "deleted": it["deleted"], "dirty": 0}
    state["seq"] = reply["seq"]

    if reply.get("events") is not None:
        cur = pairs(events)
        during_add, during_del = cur - sent_events, sent_events - cur
        merged = Counter((e["date"], e["title"]) for e in reply["events"])
        for key in map(tuple, state["local_events"]):
            if merged[key] < 1:
                merged[key] += 1
        merged = merged - during_del + during_add
        if merged != cur:
            changed = True
            events.clear()
            for d, t in merged.elements():
                events.setdefault(d, []).append(t)
        state["events"] = reply["events"]
    return changed
