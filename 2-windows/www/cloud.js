/* Optional server sync (same logic as 1-linux/cloud.py). Nothing touches the network until the user connects. */
(root => {
  const TASK_KEYS = ['text', 'time', 'pri', 'done'];
  const newState = () => ({ url: '', token: '', seq: 0, shadow: {}, events: [], localEvents: [] });
  const newId = () => [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('');
  const sig = d => JSON.stringify(Object.keys(d).sort().map(k => [k, d[k]]));
  const key = (date, title) => `${date}\n${title}`;

  function cleanUrl(url) {
    let u = url.trim().replace(/\/+$/, '');
    if (u && !u.includes('://')) u = 'https://' + u;
    if (!u.startsWith('https://') && !/^http:\/\/(localhost|127\.0\.0\.1)/.test(u)) throw new Error('Use an https:// server address');
    return u;
  }

  async function post(url, body, token) {
    const r = await fetch(url, { method: 'POST', body: JSON.stringify(body),
      headers: Object.assign({ 'Content-Type': 'application/json' }, token ? { Authorization: 'Bearer ' + token } : {}) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(r.status === 401 ? 'unauthorized' : j.error || `Server error ${r.status}`);
    return j;
  }

  // data = { events: {date: [title]}, tasks: {date: [task]}, notes: [note] }
  function localItems(data) {
    const out = new Map();
    for (const day of Object.keys(data.tasks))
      for (const t of data.tasks[day]) {
        if (t.local) continue;
        t.sid = t.sid || newId();
        const d = { day };
        TASK_KEYS.forEach(k => { d[k] = t[k]; });
        out.set(t.sid, { type: 'task', data: d, obj: t });
      }
    for (const n of data.notes) {
      if (n.local || !n.text.trim()) continue;
      n.sid = n.sid || newId();
      out.set(n.sid, { type: 'note', data: { text: n.text, pinned: n.pinned, trashed: n.deleted, edited: n.updated }, obj: n });
    }
    return out;
  }

  function track(state, data) {
    const seen = localItems(data);
    for (const [id, it] of seen) {
      const old = state.shadow[id];
      if (!old || old.deleted || old.sig !== sig(it.data))
        state.shadow[id] = { type: it.type, data: it.data, sig: sig(it.data), updated: Date.now(), deleted: 0, dirty: 1 };
    }
    for (const [id, old] of Object.entries(state.shadow))
      if (!seen.has(id) && !old.deleted) Object.assign(old, { deleted: 1, dirty: 1, updated: Date.now() });
  }

  function count(events) {
    const c = new Map();
    for (const d of Object.keys(events)) for (const t of events[d]) c.set(key(d, t), (c.get(key(d, t)) || 0) + 1);
    return c;
  }
  const bump = (c, k, n) => c.set(k, (c.get(k) || 0) + n);

  function keepLocal(state, data) {
    Object.values(data.tasks).forEach(l => l.forEach(t => { t.local = true; }));
    data.notes.forEach(n => { n.local = true; });
    state.localEvents = Object.keys(data.events).flatMap(d => data.events[d].map(t => [d, t]));
  }

  function requestBody(state, data) {
    track(state, data);
    const items = Object.entries(state.shadow).filter(([, v]) => v.dirty)
      .map(([id, v]) => ({ id, type: v.type, data: v.data, updated: v.updated, deleted: v.deleted }));
    const have = count(data.events), del = [], add = [];
    for (const [d, t] of state.localEvents) if (have.get(key(d, t)) > 0) bump(have, key(d, t), -1);
    for (const e of state.events) {
      if (have.get(key(e.date, e.title)) > 0) bump(have, key(e.date, e.title), -1);
      else del.push(e.id);
    }
    for (const [k, n] of have) {
      const i = k.indexOf('\n');
      for (let x = 0; x < n; x++) add.push({ date: k.slice(0, i), title: k.slice(i + 1) });
    }
    return { since: state.seq, items, events: { add, del } };
  }

  // returns true if anything visible changed
  function apply(state, sent, sentEvents, reply, data) {
    track(state, data);                                   // edits made while the request was in flight
    let changed = false;
    for (const it of sent.items) {
      const s = state.shadow[it.id];
      if (s && s.updated === it.updated) s.dirty = 0;
    }
    for (const it of reply.items) {
      const mine = state.shadow[it.id], d = it.data;
      if (mine && mine.dirty && mine.updated > it.updated) continue;
      const cur = localItems(data).get(it.id);
      const same = cur && !it.deleted && sig(cur.data) === sig(d);
      if (!same && !(it.deleted && !cur)) {
        changed = true;
        const obj = cur ? cur.obj : { sid: it.id };
        if (it.type === 'task') {
          for (const day of Object.keys(data.tasks)) {
            data.tasks[day] = data.tasks[day].filter(t => t !== obj);
            if (!data.tasks[day].length) delete data.tasks[day];
          }
          if (!it.deleted) {
            TASK_KEYS.forEach(k => { obj[k] = d[k]; });
            (data.tasks[d.day] = data.tasks[d.day] || []).push(obj);
          }
        } else if (it.deleted) {
          data.notes.splice(data.notes.indexOf(obj), 1);
        } else {
          Object.assign(obj, { text: d.text, pinned: d.pinned, deleted: d.trashed, updated: d.edited });
          if (!cur) data.notes.push(Object.assign(obj, { id: Math.max(Date.now(), ...data.notes.map(n => n.id + 1)) }));
        }
      }
      state.shadow[it.id] = { type: it.type, data: d, sig: sig(d), updated: it.updated, deleted: it.deleted, dirty: 0 };
    }
    state.seq = reply.seq;

    if (reply.events) {
      const cur = count(data.events), merged = new Map();
      for (const e of reply.events) bump(merged, key(e.date, e.title), 1);
      for (const [d, t] of state.localEvents) if (!(merged.get(key(d, t)) > 0)) merged.set(key(d, t), 1);
      for (const k of new Set([...cur.keys(), ...sentEvents.keys()]))     // keep in-flight event edits
        bump(merged, k, (cur.get(k) || 0) - (sentEvents.get(k) || 0));
      const all = new Set([...cur.keys(), ...merged.keys()]);
      if ([...all].some(k => (cur.get(k) || 0) !== Math.max(0, merged.get(k) || 0))) {
        changed = true;
        Object.keys(data.events).forEach(d => delete data.events[d]);
        for (const [k, n] of merged) {
          const i = k.indexOf('\n'), d = k.slice(0, i);
          for (let x = 0; x < n; x++) (data.events[d] = data.events[d] || []).push(k.slice(i + 1));
        }
      }
      state.events = reply.events;
    }
    return changed;
  }

  const api = { newState, cleanUrl, post, count, track, keepLocal, requestBody, apply };
  if (typeof module !== 'undefined') module.exports = api; else root.Cloud = api;
})(this);
